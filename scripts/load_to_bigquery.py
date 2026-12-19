"""Load the raw Olist CSV files into BigQuery (works in the free BigQuery sandbox).

Every column is loaded as STRING, exactly as it appears in the file. Type casting
and cleaning happen later in the dbt staging models.

Before running:
    pip install google-cloud-bigquery
    gcloud auth application-default login

Usage:
    python scripts/load_to_bigquery.py --project YOUR_GCP_PROJECT_ID
"""
import argparse
import csv
from pathlib import Path

from google.cloud import bigquery

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
DATASET = "olist_raw"

TABLES = {
    "olist_orders_dataset.csv": "orders",
    "olist_order_items_dataset.csv": "order_items",
    "olist_order_payments_dataset.csv": "order_payments",
    "olist_order_reviews_dataset.csv": "order_reviews",
    "olist_customers_dataset.csv": "customers",
    "olist_products_dataset.csv": "products",
    "olist_sellers_dataset.csv": "sellers",
}


def header_of(path: Path) -> list[str]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return next(csv.reader(f))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", required=True, help="Google Cloud project ID")
    parser.add_argument("--location", default="EU")
    args = parser.parse_args()

    client = bigquery.Client(project=args.project)
    dataset = bigquery.Dataset(f"{args.project}.{DATASET}")
    dataset.location = args.location
    client.create_dataset(dataset, exists_ok=True)

    for file_name, table in TABLES.items():
        path = RAW_DIR / file_name
        schema = [bigquery.SchemaField(col, "STRING") for col in header_of(path)]
        job_config = bigquery.LoadJobConfig(
            source_format=bigquery.SourceFormat.CSV,
            skip_leading_rows=1,
            schema=schema,
            allow_quoted_newlines=True,  # review comments contain line breaks
            write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
        )
        table_id = f"{args.project}.{DATASET}.{table}"
        with path.open("rb") as f:
            client.load_table_from_file(f, table_id, job_config=job_config).result()
        rows = client.get_table(table_id).num_rows
        print(f"{DATASET}.{table:<15} {rows:>8,} rows")


if __name__ == "__main__":
    main()
