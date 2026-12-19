"""Load the raw Olist CSV files into a local DuckDB database.

Every column is loaded as text, exactly as it appears in the file. Type casting
and cleaning happen later in the dbt staging models, so the raw layer is always
an untouched copy of the source.

Usage:
    python scripts/load_to_duckdb.py
"""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
DB_PATH = ROOT / "olist.duckdb"
SCHEMA = "olist_raw"

# file name -> table name
TABLES = {
    "olist_orders_dataset.csv": "orders",
    "olist_order_items_dataset.csv": "order_items",
    "olist_order_payments_dataset.csv": "order_payments",
    "olist_order_reviews_dataset.csv": "order_reviews",
    "olist_customers_dataset.csv": "customers",
    "olist_products_dataset.csv": "products",
    "olist_sellers_dataset.csv": "sellers",
}


def main() -> None:
    con = duckdb.connect(str(DB_PATH))
    con.execute(f"create schema if not exists {SCHEMA}")
    for file_name, table in TABLES.items():
        path = RAW_DIR / file_name
        if not path.exists():
            raise FileNotFoundError(
                f"{path} not found. Download the dataset from Kaggle into data/raw/ (see README)."
            )
        con.execute(
            f"""
            create or replace table {SCHEMA}.{table} as
            select * from read_csv(?, header = true, all_varchar = true)
            """,
            [str(path)],
        )
        rows = con.execute(f"select count(*) from {SCHEMA}.{table}").fetchone()[0]
        print(f"{SCHEMA}.{table:<15} {rows:>8,} rows")
    con.close()


if __name__ == "__main__":
    main()
