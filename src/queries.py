"""Small helper: load named queries from sql/analysis_queries.sql and run them."""
import re
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB_FILE = ROOT / "data" / "retail.db"
SQL_FILE = ROOT / "sql" / "analysis_queries.sql"


def load_queries() -> dict[str, str]:
    text = SQL_FILE.read_text(encoding="utf-8")
    parts = re.split(r"^-- name:\s*(\w+)\s*$", text, flags=re.MULTILINE)
    # parts = [header, name1, sql1, name2, sql2, ...]
    return {name: sql.strip() for name, sql in zip(parts[1::2], parts[2::2])}


def run(name: str) -> pd.DataFrame:
    """Run one named query and return the result as a DataFrame."""
    with sqlite3.connect(DB_FILE) as con:
        return pd.read_sql_query(load_queries()[name], con)


if __name__ == "__main__":
    for q in load_queries():
        print(f"\n=== {q} ===")
        print(run(q).head(8).to_string(index=False))
