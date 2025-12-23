# tools_mysql.py
# Minimal MySQL runner using SQLAlchemy + PyMySQL

from typing import Optional
import pandas as pd
from sqlalchemy import create_engine, text
import os


def run_sql(sql: str, conn_url: Optional[str] = None) -> pd.DataFrame:
    """
    Execute SQL against MySQL and return a DataFrame.
    Connection string is read from MYSQL_URL if conn_url is not provided.
    Example URL:
      mysql+pymysql://user:password@localhost:3306/analytics?charset=utf8mb4
    """
    conn_url = conn_url or os.getenv("MYSQL_URL")
    if not conn_url:
        raise RuntimeError("MYSQL_URL is not set. Provide in env or pass conn_url.")

    # pool_pre_ping=True to survive idle connections; future=True for 2.0 style
    engine = create_engine(conn_url, pool_pre_ping=True, future=True)
    with engine.begin() as conn:
        df = pd.read_sql(text(sql), conn)
    return df

