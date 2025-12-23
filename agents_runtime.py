# agents_runtime.py
# Orchestrates the RFM pipeline. Prefers OpenAI Agents SDK if available,
# falls back to a local (simple) pipeline. Uses MySQL via SQLAlchemy.

from typing import Optional, List, Dict
import pandas as pd
import os

# Try Agents SDK; fallback if unavailable
_AGENTS_AVAILABLE = True
try:
    from openai_agents import Agent, tool, session, handoff  # type: ignore
    from openai import OpenAI  # noqa: F401
except Exception:
    _AGENTS_AVAILABLE = False

from tools_mysql import run_sql
from tools_rfm import compute_rfm
from tools_viz import plot_segment_bars


def local_rfm_pipeline(
    db_url: Optional[str],
    table: str,
    customer_col: str = "customer_id",
    date_col: str = "order_date",
    amount_col: str = "amount",
) -> Dict[str, object]:
    """
    Fallback pipeline without Agents SDK: SQL -> RFM -> chart -> insights.
    Returns:
      { "rfm": pd.DataFrame, "png_b64": str, "insights": str }
    """
    if not db_url:
        db_url = os.getenv("MYSQL_URL")
    if not db_url:
        raise RuntimeError("MYSQL_URL is not set. Provide in env or pass db_url param.")

    sql = f"SELECT {customer_col}, {date_col}, {amount_col} FROM {table};"
    df = run_sql(sql, conn_url=db_url)

    if df is None or df.empty:
        return {"rfm": pd.DataFrame(), "png_b64": "", "insights": "No rows returned from warehouse."}

    rfm = compute_rfm(df, customer_col=customer_col, date_col=date_col, amount_col=amount_col)
    png_b64 = plot_segment_bars(rfm)

    seg_counts = rfm["Segment"].value_counts(dropna=False).to_dict()
    champions = int(seg_counts.get("Champion", 0))
    lapsed = int(seg_counts.get("Lapsed", 0))
    total = int(len(rfm))
    insight = (
        f"RFM complete on {total} customers — Champions: {champions}, Lapsed: {lapsed}. "
        "Prioritize retention campaigns for Lapsed; build VIP perks for Champions."
    )

    return {"rfm": rfm, "png_b64": png_b64, "insights": insight}


def run_rfm_with_agents(
    db_url: Optional[str],
    table: str,
    customer_col: str = "customer_id",
    date_col: str = "order_date",
    amount_col: str = "amount",
) -> Dict[str, object]:
    """
    Run via OpenAI Agents SDK if available; else fallback.
    For simplicity, even on Agents path we return the local pipeline output,
    so Streamlit always gets a consistent result shape.
    """
    if not _AGENTS_AVAILABLE:
        return local_rfm_pipeline(db_url, table, customer_col, date_col, amount_col)

    # Agents tools
    @tool
    def sql_tool(sql: str) -> Dict[str, object]:
        df = run_sql(sql, conn_url=db_url or os.getenv("MYSQL_URL"))
        return {
            "rows": 0 if df is None else len(df),
            "columns": [] if df is None else list(df.columns),
            "data": [] if df is None else df.to_dict(orient="records"),
        }

    @tool
    def rfm_tool(table_data: List[Dict]) -> Dict[str, object]:
        df = pd.DataFrame(table_data)
        rfm = compute_rfm(df, customer_col=customer_col, date_col=date_col, amount_col=amount_col)
        return {"table": rfm.to_dict(orient="records")}

    @tool
    def viz_tool(table_data: List[Dict]) -> Dict[str, object]:
        df = pd.DataFrame(table_data)
        png_b64 = plot_segment_bars(df)
        return {"image_png_b64": png_b64}

    # Define Agents
    router = Agent(name="Router", instructions="Hand off to SQL for RFM data.")
    sql_agent = Agent(
        name="SQLAnalyst",
        instructions=(
            "Use sql_tool to select customer_id, order_date, amount for RFM from the specified table. "
            "Then hand off to RFM."
        ),
        tools=[sql_tool],
    )
    rfm_agent = Agent(
        name="RFMAgent",
        instructions="Use rfm_tool to compute RFM. Then call viz_tool to generate chart. Hand off to Insights.",
        tools=[rfm_tool, viz_tool],
    )
    insights = Agent(
        name="InsightWriter",
        instructions=(
            "Write a concise summary with counts per Segment and next-step actions for Champions and Lapsed."
        ),
    )

    @router.on_message
    def route(msg, ctx):
        return handoff(sql_agent)

    @sql_agent.on_handoff
    def after_sql(result, ctx):
        ctx["transactions"] = result.get("data", [])
        return handoff(rfm_agent)

    @rfm_agent.on_handoff
    def after_rfm(result, ctx):
        ctx["rfm_table"] = result.get("table", [])
        return handoff(insights)

    # Run a session (side-effectful) – we still return a stable local result for Streamlit
    s = session(agents=[router, sql_agent, rfm_agent, insights])
    prompt = (
        f"Please run RFM analysis using table '{table}' with columns "
        f"{customer_col}, {date_col}, {amount_col}."
    )
    _ = s.run(prompt)

    # Return local pipeline output (deterministic shape for UI)
    return local_rfm_pipeline(db_url, table, customer_col, date_col, amount_col)


if __name__ == "__main__":
    # Simple manual test (expects MYSQL_URL env and a `transactions` table)
    out = run_rfm_with_agents(
        db_url=os.getenv("MYSQL_URL"),
        table="transactions",
        customer_col="customer_id",
        date_col="order_date",
        amount_col="amount",
    )
    print({k: (type(v).__name__ if k != "insights" else v) for k, v in out.items()})

