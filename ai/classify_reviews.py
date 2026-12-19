"""Use an LLM (Google Gemini) to sort negative customer reviews into complaint themes.

Why: about 10% of reviews are 1-2 stars, and their comments are free text in
Portuguese. Reading thousands of them by hand is slow; a numeric score alone
doesn't say WHAT went wrong. An LLM turns the text into a theme column that
can be counted, charted and joined back to fct_orders.

The script only sends review text (no customer data) and samples a few hundred
reviews by default to stay within the free API tier.

Setup:
    pip install google-genai
    export GEMINI_API_KEY="your key from https://aistudio.google.com"

Usage:
    python ai/classify_reviews.py --sample 300          # real run
    python ai/classify_reviews.py --sample 50 --dry-run  # test the pipeline without the API

Output: data/ai/review_themes.csv
"""
import argparse
import csv
import json
import os
import random
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
OUT_PATH = ROOT / "data" / "ai" / "review_themes.csv"
# Model names change over time; set GEMINI_MODEL if this one is retired.
MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
BATCH_SIZE = 25

THEMES = [
    "late_or_not_delivered",
    "wrong_or_incomplete_order",
    "damaged_or_defective",
    "poor_quality_or_not_as_described",
    "seller_or_support_problem",
    "other",
]

PROMPT = """You are helping a data analyst at a Brazilian e-commerce marketplace.
Below are negative customer reviews written in Portuguese, as a JSON list.
For each review, choose exactly one theme from this list:
{themes}

Return a JSON list with one object per review, in the same order, with keys:
  "review_id"  - copied from the input
  "theme"      - one theme from the list above
  "summary_en" - a short English summary of the complaint (max 12 words)

Reviews:
{reviews}
"""


def load_negative_reviews(sample: int, seed: int) -> list[dict]:
    con = duckdb.connect(str(ROOT / "olist.duckdb"), read_only=True)
    rows = con.execute(
        """
        select review_id, order_id, review_score, comment_message
        from main_intermediate.int_order_reviews_latest
        where review_score <= 2
          and comment_message is not null
          and length(comment_message) >= 15
        order by review_id
        """
    ).fetchall()
    con.close()
    random.Random(seed).shuffle(rows)
    keys = ["review_id", "order_id", "review_score", "comment"]
    return [dict(zip(keys, r)) for r in rows[:sample]]


def classify_with_gemini(batch: list[dict]) -> list[dict]:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    payload = [{"review_id": r["review_id"], "text": r["comment"]} for r in batch]
    response = client.models.generate_content(
        model=MODEL,
        contents=PROMPT.format(
            themes="\n".join(f"- {t}" for t in THEMES),
            reviews=json.dumps(payload, ensure_ascii=False),
        ),
        config=types.GenerateContentConfig(
            temperature=0,
            response_mime_type="application/json",
        ),
    )
    return json.loads(response.text)


def classify_dry_run(batch: list[dict]) -> list[dict]:
    """Keyword stand-in so the pipeline can be tested without an API key."""
    rules = [
        ("late_or_not_delivered", ["receb", "entreg", "chegou", "atras", "prazo"]),
        ("wrong_or_incomplete_order", ["errad", "faltou", "falta", "diferente", "apenas"]),
        ("damaged_or_defective", ["quebr", "defeito", "danific", "funciona"]),
        ("poor_quality_or_not_as_described", ["qualidade", "pior", "ruim"]),
        ("seller_or_support_problem", ["vendedor", "resposta", "contato", "lojas"]),
    ]
    out = []
    for r in batch:
        text = r["comment"].lower()
        theme = next((t for t, words in rules if any(w in text for w in words)), "other")
        out.append({"review_id": r["review_id"], "theme": theme, "summary_en": "(dry run)"})
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", type=int, default=300)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    reviews = load_negative_reviews(args.sample, args.seed)
    classify = classify_dry_run if args.dry_run else classify_with_gemini
    by_id = {r["review_id"]: r for r in reviews}

    results = []
    for start in range(0, len(reviews), BATCH_SIZE):
        batch = reviews[start:start + BATCH_SIZE]
        for item in classify(batch):
            source = by_id.get(item.get("review_id"))
            if source is None:
                continue  # ignore anything the model invented
            theme = item.get("theme") if item.get("theme") in THEMES else "other"
            results.append({
                "review_id": source["review_id"],
                "order_id": source["order_id"],
                "review_score": source["review_score"],
                "theme": theme,
                "summary_en": item.get("summary_en", ""),
                "comment_pt": source["comment"],
            })
        print(f"classified {min(start + BATCH_SIZE, len(reviews))}/{len(reviews)}")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)

    counts = {}
    for r in results:
        counts[r["theme"]] = counts.get(r["theme"], 0) + 1
    print(f"\nSaved {len(results)} rows to {OUT_PATH}")
    for theme, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        print(f"  {theme:<34} {n:>4}  ({n / len(results):.0%})")


if __name__ == "__main__":
    main()
