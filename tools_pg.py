# tools_pg.py
import os
import pandas as pd
import psycopg2
import psycopg2.extras
from typing import Optional  # <-- added

def run_sql(sql: str, conn_url: Optional[str] = None) -> pd.DataFrame:
    """Execute SQL against Postgres and return a DataFrame.
    Use POSTGRES_URL env var if conn_url is not provided.
    """
    conn_url = conn_url or os.getenv("POSTGRES_URL")
    if not conn_url:
        raise RuntimeError("POSTGRES_URL is not set. Provide in env or pass conn_url param.")

    conn = psycopg2.connect(conn_url)
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql)
            rows = cur.fetchall()
            df = pd.DataFrame(rows)
    finally:
        conn.close()
    return df

