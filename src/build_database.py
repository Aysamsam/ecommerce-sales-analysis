"""
Step 1 of the project: load the raw Excel file, clean it, and save it to a
SQLite database (data/retail.db) so we can analyse it with SQL.

Run from the project folder:
    python src/build_database.py
"""
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_FILE = ROOT / "data" / "raw" / "online_retail_II.xlsx"
DB_FILE = ROOT / "data" / "retail.db"

# Stock codes that are not real products (postage, fees, manual adjustments...)
NON_PRODUCT_CODES = {
    "POST", "DOT", "M", "D", "C2", "BANK CHARGES", "AMAZONFEE", "S", "B",
    "CRUK", "PADS", "ADJUST", "ADJUST2", "TEST001", "TEST002", "SP1002",
}


def load_raw() -> pd.DataFrame:
    """The Excel file has one sheet per year (2009-2010 and 2010-2011)."""
    print("Reading Excel file (this takes a minute or two)...")
    sheets = pd.read_excel(RAW_FILE, sheet_name=None, dtype={"Invoice": str, "StockCode": str})
    df = pd.concat(sheets.values(), ignore_index=True)
    df.columns = ["invoice", "stock_code", "description", "quantity",
                  "invoice_date", "price", "customer_id", "country"]
    return df


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (clean sales lines, cleaning log)."""
    log = [("Raw rows", len(df))]

    df = df.drop_duplicates()
    log.append(("After removing exact duplicates", len(df)))

    # Invoices starting with "C" are cancellations / returns.
    # A cancellation with the same customer, product and quantity as an earlier
    # order means that order never really happened (e.g. an 80,995-unit typo),
    # so we drop those original orders too.
    is_cancel = df["invoice"].str.startswith("C")
    key = ["customer_id", "stock_code", "abs_qty"]
    df = df.assign(abs_qty=df["quantity"].abs())
    cancelled = df.loc[is_cancel & df["customer_id"].notna(), key].drop_duplicates()
    matched = df[~is_cancel].reset_index().merge(cancelled, on=key)["index"]
    df = df[~is_cancel].drop(index=matched).drop(columns="abs_qty")
    log.append(("After removing cancellations and the orders they cancel", len(df)))

    df = df[(df["quantity"] > 0) & (df["price"] > 0)]
    log.append(("After removing zero/negative quantity or price", len(df)))

    df = df[~df["stock_code"].str.upper().isin(NON_PRODUCT_CODES)]
    log.append(("After removing non-product lines (postage, fees...)", len(df)))

    df = df.copy()
    df["customer_id"] = df["customer_id"].astype("Int64")
    df["description"] = df["description"].str.strip()
    df["revenue"] = (df["quantity"] * df["price"]).round(2)
    df["invoice_date"] = pd.to_datetime(df["invoice_date"])

    return df, pd.DataFrame(log, columns=["step", "rows"])


def save(df: pd.DataFrame, log: pd.DataFrame) -> None:
    DB_FILE.unlink(missing_ok=True)
    out = df.copy()
    out["invoice_date"] = out["invoice_date"].dt.strftime("%Y-%m-%d %H:%M:%S")
    with sqlite3.connect(DB_FILE) as con:
        out.to_sql("sales", con, index=False)
        log.to_sql("cleaning_log", con, index=False)
        con.execute("CREATE INDEX idx_sales_customer ON sales(customer_id)")
        con.execute("CREATE INDEX idx_sales_date ON sales(invoice_date)")
    print(f"Saved {len(df):,} clean rows to {DB_FILE.relative_to(ROOT)}")


if __name__ == "__main__":
    raw = load_raw()
    sales, cleaning_log = clean(raw)
    print(cleaning_log.to_string(index=False))
    save(sales, cleaning_log)
