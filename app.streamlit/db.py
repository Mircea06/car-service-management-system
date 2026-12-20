import pandas as pd
import psycopg2
import streamlit as st


def get_connection():
    cfg = st.secrets["postgres"]
    return psycopg2.connect(
        host=cfg["host"],
        port=cfg["port"],
        dbname=cfg["dbname"],
        user=cfg["user"],
        password=cfg["password"],
    )


def run_query(sql: str, params: tuple | list | None = None) -> pd.DataFrame:
    """Execute a parameterized SELECT query and return the result as a DataFrame."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
            columns = [desc[0] for desc in cur.description]
    return pd.DataFrame(rows, columns=columns)


def execute_action(sql: str, params: tuple | list | None = None) -> int:
    """Execute a parameterized INSERT, UPDATE, or DELETE statement and return affected rows."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            affected = cur.rowcount
        conn.commit()
    return affected