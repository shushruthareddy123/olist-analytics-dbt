# Olist E-commerce Analytics with dbt and BigQuery

An end-to-end analytics pipeline for 100k real orders from Olist, a Brazilian online marketplace.
Raw CSV files are loaded into a warehouse, cleaned and modelled with **dbt**, checked by **62 automated data tests**, and turned into tables a Power BI dashboard can read.

The same project runs on **BigQuery** (cloud) and on **DuckDB** (locally, no account needed).

**Main finding:** delivery timing drives customer satisfaction. Orders that arrive more than a week late average **1.7 stars**, against **4.3 stars** for orders that arrive early. 80% of reviews on very late orders are negative.

![Review score by delivery timing](docs/images/reviews_by_delivery_timing.png)

---

## What this project shows

| Skill | Where |
|---|---|
| SQL data modelling (staging → intermediate → marts) | `models/` |
| dbt: sources, refs, seeds, macros, generic and custom tests, documentation | whole project |
| Cloud data warehouse: BigQuery | `scripts/load_to_bigquery.py`, `profiles.example.yml` |
| Data quality: finding and documenting real issues in source data | `tests/`, [Data quality findings](#data-quality-findings) |
| Cross-database SQL (one codebase for BigQuery and DuckDB) | `macros/casting.sql` |
| Using an LLM in an analytics workflow | `ai/classify_reviews.py` |
| Business analysis and communication | [Key findings](#key-findings) |

## Architecture

```
CSV files (Kaggle)
   │  scripts/load_to_bigquery.py  or  scripts/load_to_duckdb.py
   ▼
olist_raw            7 tables, every column loaded as text (untouched copy of the source)
   │
   ▼
staging (views)      7 models: rename, cast types, standardise text, translate categories
   │
   ▼
intermediate (views) 3 models: one row per order for items, payments and reviews
   │
   ▼
marts (tables)       fct_orders, dim_customers, dim_sellers,
                     mart_monthly_kpis, mart_category_performance,
                     mart_delivery_impact_on_reviews      → Power BI / Looker Studio
```

## Key findings

All figures come from the marts in this project (orders from Jan 2017 to Aug 2018 for trends).

1. **Late delivery is the biggest driver of bad reviews.** 6.8% of delivered orders arrive after the promised date. Their average score falls to 2.7 (1–7 days late) and 1.7 (8+ days late), against 4.2–4.3 for on-time orders.
2. **Lateness is regional.** Alagoas (AL) has a 21% late rate and Maranhão (MA) 17%, against 6.8% overall. Average delivery takes 12.5 days nationally and over 20 days in several north-eastern states.
3. **Almost nobody comes back.** Only 3.0% of 94,990 customers ordered more than once. Growth depends on new customers, which makes first-order experience (point 1) even more important.
4. **Revenue grew about 8x during 2017 and then levelled off** at roughly 1.0–1.2 million BRL a month through 2018, with a peak in November 2017.
5. **Top categories by revenue:** health & beauty (1.26M BRL), watches & gifts (1.20M) and bed, bath & table (1.04M). Office furniture has the lowest average review score of any large category (3.5).

![Monthly revenue](docs/images/monthly_revenue.png)

**Recommendation:** set delivery estimates per region from actual delivery times, and prioritise logistics fixes for the north-east. Reducing late orders protects review scores, which matter more when almost every order comes from a first-time customer.

## Data quality findings

The tests do not just pass: four of them are set to **warn** because they found real problems in the source data. Each one is documented in its test file.

| Issue | Rows | How it is handled |
|---|---|---|
| Orders with more than one review | 555 orders | `int_order_reviews_latest` keeps the most recent review |
| review_ids reused across orders | 802 ids | Not used as a key; order_id is the key |
| Carrier date earlier than purchase date | 166 orders | Warning test; likely a time-zone or entry error in the source |
| Payments differ from items + freight by more than 1 BRL | 249 orders | Warning test; mostly card interest added to the payment |
| Order marked delivered but no delivery date | 8 orders | Warning test; excluded from delivery metrics |
| Payment type `not_defined` | 3 payments | Warning test |
| Products with no category | 610 products | Labelled `unknown` so revenue still adds up |
| Categories missing from the translation file | 2 categories | Labelled `untranslated` |
| One customer_id per order instead of per person | 99,441 ids for 96,096 people | `dim_customers` uses customer_unique_id |

## Using AI in the workflow

About 10% of reviews are 1–2 stars, and the comments are free text in Portuguese. `ai/classify_reviews.py` sends a sample of these comments to Google's Gemini API and gets back a complaint theme (late delivery, wrong item, damaged, poor quality, seller problem, other) plus a short English summary. That turns unreadable text into a column you can count and chart.

- Only review text is sent, never customer data.
- The script checks every answer: unknown themes become `other`, and IDs the model did not receive are dropped.
- `--dry-run` tests the whole pipeline with a keyword rule instead of the API.

```bash
export GEMINI_API_KEY="your key from aistudio.google.com"
python ai/classify_reviews.py --sample 300
```

## How to run it

### Option A: on your laptop (DuckDB, no account needed)

```bash
git clone <this repo> && cd olist-analytics-dbt
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 1. Download the dataset from Kaggle and unzip the CSV files into data/raw/
#    https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
python scripts/load_to_duckdb.py

# 2. Build and test everything
cp profiles.example.yml profiles.yml
dbt build --profiles-dir .

# 3. Charts for the README
python scripts/make_charts.py
```

### Option B: on BigQuery (free sandbox, no credit card)

1. Create a project in the [Google Cloud console](https://console.cloud.google.com/bigquery) and enable the BigQuery sandbox.
2. Log in from your terminal: `gcloud auth application-default login`
3. Load the raw data: `python scripts/load_to_bigquery.py --project YOUR_GCP_PROJECT_ID`
4. Put your project ID into `profiles.yml` under the `bq` target, then run:

```bash
dbt build --profiles-dir . --target bq
```

Sandbox tables expire after 60 days; rerun the two commands above to rebuild.

### Dashboard

Connect Power BI (Get Data → Google BigQuery) to the `olist_marts` dataset and build from `mart_monthly_kpis`, `mart_category_performance` and `mart_delivery_impact_on_reviews`.

### Documentation site

```bash
dbt docs generate --profiles-dir . && dbt docs serve --profiles-dir .
```

## Project structure

```
├── ai/classify_reviews.py         LLM review classification (Gemini)
├── data/raw/                     CSV files (not committed; download from Kaggle)
├── docs/images/                  README charts
├── macros/casting.sql            safe casts that work on BigQuery and DuckDB
├── models/
│   ├── staging/                  7 models + sources and tests
│   ├── intermediate/             3 models: items, payments, reviews per order
│   └── marts/                    6 models: facts, dimensions, KPI tables
├── scripts/                      load to DuckDB / BigQuery, make charts
├── seeds/                        Portuguese → English category names
└── tests/                        custom data-quality tests + 2 generic tests
```

## Data source and licence

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), published on Kaggle under CC BY-NC-SA 4.0. The data is not included in this repository.

## How this project was built

I built this project with help from Claude, an AI assistant, which wrote the first version of the code. I reviewed every model and test, ran the pipeline, and checked the results against the data.
