# tools_rfm.py
from typing import Optional
import pandas as pd


def compute_rfm(
    df: pd.DataFrame,
    customer_col: str = "customer_id",
    date_col: str = "order_date",
    amount_col: str = "amount",
) -> pd.DataFrame:
    """
    Compute RFM scores and segments from a transactions dataframe.
    Expected columns: customer_id, order_date, amount
    """
    if df is None or df.empty:
        return pd.DataFrame(columns=[customer_col, "recency", "frequency", "monetary", "RFM_Segment", "RFM_Score", "Segment"])

    # Coerce types
    df = df.copy()
    df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
    df = df.dropna(subset=[date_col])

    NOW = df[date_col].max() + pd.Timedelta(days=1)
    grouped = df.groupby(customer_col).agg({
        date_col: lambda x: (NOW - x.max()).days,
        customer_col: 'count',
        amount_col: 'sum'
    })
    rfm = grouped.rename(columns={date_col: 'recency', customer_col: 'frequency', amount_col: 'monetary'})

    # Quartile scoring; rank where ties could break qcut
    rfm['R_score'] = pd.qcut(rfm['recency'], 4, labels=[4, 3, 2, 1])
    rfm['F_score'] = pd.qcut(rfm['frequency'].rank(method='first'), 4, labels=[1, 2, 3, 4])
    rfm['M_score'] = pd.qcut(rfm['monetary'].rank(method='first'), 4, labels=[1, 2, 3, 4])

    rfm['RFM_Segment'] = rfm[['R_score', 'F_score', 'M_score']].astype(str).agg(''.join, axis=1)
    rfm['RFM_Score'] = rfm[['R_score', 'F_score', 'M_score']].astype(int).sum(axis=1)

    # Segment buckets
    rfm['Segment'] = pd.cut(
        rfm['RFM_Score'],
        bins=[0, 5, 7, 9, 12],
        labels=["Lapsed", "Needs Attention", "Loyal", "Champion"]
    )

    rfm = rfm.reset_index().rename(columns={customer_col: "customer_id"})
    return rfm

