# tools_viz.py
from typing import Optional
import io, base64
import matplotlib.pyplot as plt
import pandas as pd


def plot_segment_bars(rfm_table: pd.DataFrame) -> str:
    """
    Return a base64 PNG of RFM segment distribution bar chart.
    NOTE: Do not set explicit colors or styles to keep defaults.
    """
    if rfm_table is None or rfm_table.empty or "Segment" not in rfm_table.columns:
        return ""

    counts = rfm_table["Segment"].value_counts().sort_index()
    plt.figure()
    counts.plot(kind='bar')
    plt.title("Customer Distribution by RFM Segment")
    plt.xlabel("Segment")
    plt.ylabel("Count")

    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format="png")
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("utf-8")

