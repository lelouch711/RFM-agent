# app.py  (MySQL version)
import os, base64
import streamlit as st
import pandas as pd

from agents_runtime import run_rfm_with_agents  # uses tools_mysql under the hood

st.set_page_config(page_title="Agentic RFM Analyst — MySQL", layout="wide")
st.title("🧠 Agentic Data Analyst — RFM on MySQL")

with st.sidebar:
    st.header("Settings")
    default_db = os.getenv(
        "MYSQL_URL",
        "mysql+pymysql://user:password@localhost:3306/analytics?charset=utf8mb4"  \\this is not my real password just a placeholder
    )
    db_url = st.text_input("MySQL URL", value=default_db, type="password")
    table = st.text_input("Transactions table", value="transactions")
    st.caption("Expected columns in table: customer_id (text), order_date (date), amount (numeric)")
    customer_col = st.text_input("Customer column", value="customer_id")
    date_col = st.text_input("Date column", value="order_date")
    amount_col = st.text_input("Amount column", value="amount")
    run_btn = st.button("▶️ Run RFM Analysis")

if run_btn:
    with st.status("Running analysis...", expanded=True) as status:
        try:
            result = run_rfm_with_agents(
                db_url=db_url,
                table=table,
                customer_col=customer_col,
                date_col=date_col,
                amount_col=amount_col,
            )
            rfm_df = result.get("rfm", pd.DataFrame())
            png_b64 = result.get("png_b64", "")
            insights = result.get("insights", "")

            if rfm_df is None or rfm_df.empty:
                st.warning("No data returned. Check your connection, table name, or column mappings.")
            else:
                st.subheader("RFM Results")
                st.dataframe(rfm_df.head(100), use_container_width=True)

                if png_b64:
                    st.subheader("Segment Distribution")
                    st.image(base64.b64decode(png_b64), use_column_width=True)

                st.subheader("Insights")
                st.write(insights)

                csv = rfm_df.to_csv(index=False).encode("utf-8")
                st.download_button("⬇️ Download RFM CSV", csv, "rfm_results.csv", "text/csv")
            status.update(label="Done", state="complete")
        except Exception as e:
            status.update(label="Failed", state="error")
            st.error(f"Error: {e}")

st.markdown("---")
st.caption("Tip: export MYSQL_URL in your shell for convenience, then leave the field blank to use it.")

