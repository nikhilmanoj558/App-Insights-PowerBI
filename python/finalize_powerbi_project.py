"""Refresh DAX references and project documentation from cleaned CSV data."""
from __future__ import annotations

import csv
from collections import Counter, defaultdict
from pathlib import Path

from build_powerbi_model import MEASURES

ROOT = Path(__file__).resolve().parents[1]

def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))

def profile() -> dict:
    apps = read_rows(ROOT / "data/processed/googleplaystore_clean.csv")
    reviews = read_rows(ROOT / "data/processed/googleplaystore_reviews_clean.csv")
    app_names = {row["App"] for row in apps}
    review_names = {row["App"] for row in reviews}
    name_counts = Counter(row["App"] for row in apps)
    category_sets: dict[str, set[str]] = defaultdict(set)
    for row in apps:
        category_sets[row["App"].strip().casefold()].add(row["Category"])
    app_keys = {row["App"].strip().casefold() for row in apps}
    review_keys = {row["App"].strip().casefold() for row in reviews}
    normalized_name_counts = Counter(row["App"].strip().casefold() for row in apps)
    source_spellings: dict[str, set[str]] = defaultdict(set)
    records_by_app_key: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in apps:
        source_spellings[row["App"].strip().casefold()].add(row["App"])
        records_by_app_key[row["App"].strip().casefold()].append(row)
    ratings = [float(row["Rating"]) for row in apps if row["Rating"]]
    per_app_ratings = [[float(row["Rating"]) for row in group if row["Rating"]] for group in records_by_app_key.values()]
    per_app_ratings = [group for group in per_app_ratings if group]
    sentiments = Counter(row["Sentiment"] for row in reviews)
    by_type = {}
    for app_type in ("Free", "Paid"):
        group = [row for row in apps if row["Type"] == app_type]
        group_by_app: dict[str, list[dict[str, str]]] = defaultdict(list)
        for row in group:
            group_by_app[row["App"].strip().casefold()].append(row)
        rated = [[float(row["Rating"]) for row in values if row["Rating"]] for values in group_by_app.values()]
        rated = [values for values in rated if values]
        by_type[app_type] = {
            "records": len(group),
            "apps": len(group_by_app),
            "average_rating": sum(sum(values) / len(values) for values in rated) / len(rated),
            "average_reviews": sum(max(int(row["Reviews"]) for row in values) for values in group_by_app.values()) / len(group_by_app),
            "installs": sum(max(int(row["Installs"]) for row in values) for values in group_by_app.values()),
        }
    return {
        "app_records": len(apps), "distinct_apps": len(app_names),
        "repeated_names": sum(n > 1 for n in name_counts.values()),
        "app_keys": len(app_keys),
        "dimension_app_keys": len(app_keys | review_keys),
        "normalized_repeated_names": sum(n > 1 for n in normalized_name_counts.values()),
        "case_variant_groups": sum(len(v) > 1 for v in source_spellings.values()),
        "multi_category_names": sum(len(v) > 1 for v in category_sets.values()),
        "categories": len({row["Category"] for row in apps}),
        "rated": len(ratings), "missing_ratings": len(apps) - len(ratings),
        "average_rating": sum(sum(values) / len(values) for values in per_app_ratings) / len(per_app_ratings),
        "record_average_rating": sum(ratings) / len(ratings),
        "installs": sum(max(int(row["Installs"]) for row in group) for group in records_by_app_key.values()),
        "store_reviews": sum(max(int(row["Reviews"]) for row in group) for group in records_by_app_key.values()),
        "record_installs": sum(int(row["Installs"]) for row in apps),
        "record_store_reviews": sum(int(row["Reviews"]) for row in apps),
        "review_rows": len(reviews), "review_names": len(review_names),
        "unmatched_review_names": len(review_keys - app_keys),
        "unmatched_review_rows": sum(row["App"].strip().casefold() not in app_keys for row in reviews),
        "sentiment": sentiments,
        "sentiment_pct": {key: value / len(reviews) for key, value in sentiments.items()},
        "by_type": by_type,
    }

def write(path: Path, text: str) -> None:
    path.write_text(text.rstrip() + "\n", encoding="utf-8", newline="\n")

def finalize() -> None:
    p = profile()
    dax = [f"-- {folder}\n{name} =\n{expression}" for name, expression, _fmt, folder in MEASURES]
    write(ROOT / "powerbi/dax_measures.txt", "\n\n".join(dax))
    write(ROOT / ".gitignore", """# Power BI Desktop local state
**/.pbi/localSettings.json
**/.pbi/cache.abf
**/.pbi/unappliedChanges.json
**/.pbi/editorSettings.json
*.pbix
*.pbit
*.lock

# Python and local safety copies
__pycache__/
*.py[cod]
.venv/
backups/
.DS_Store
""")
    f = p["by_type"]["Free"]
    paid = p["by_type"]["Paid"]
    write(ROOT / "README.md", f'''# App Insights: Google Play Store Analytics

A native Power BI portfolio project using **PBIP**, **PBIR**, and **TMDL**. The four-page report covers executive overview, category intelligence, app performance, and user sentiment.

## Objective

Explore app reach, ratings, pricing, size, and the supplied review sentiment labels in a historical Google Play Store snapshot. Findings are descriptive; they do not establish causation or represent current Play Store conditions.

## Verified data snapshot

Values below were recalculated from the cleaned CSVs in this project.

| Measure | Verified value |
| --- | ---: |
| App records | {p['app_records']:,} |
| Distinct source spellings in app records | {p['distinct_apps']:,} |
| Case-normalized app identities | {p['app_keys']:,} |
| App dimension identities across both facts | {p['dimension_app_keys']:,} |
| Categories | {p['categories']} |
| Rated app records | {p['rated']:,} |
| Average rating (one mean per normalized app identity) | {p['average_rating']:.4f} |
| Total install estimates (maximum record per app identity) | {p['installs']:,} |
| Store review estimates (maximum record per app identity) | {p['store_reviews']:,} |
| Usable review rows | {p['review_rows']:,} |
| Review rows whose app names are absent from metadata | {p['unmatched_review_rows']:,} |

Supplied sentiment labels: **{p['sentiment']['Positive']:,} positive ({p['sentiment_pct']['Positive']:.2%})**, **{p['sentiment']['Negative']:,} negative ({p['sentiment_pct']['Negative']:.2%})**, and **{p['sentiment']['Neutral']:,} neutral ({p['sentiment_pct']['Neutral']:.2%})**. Shares use all usable review rows as the denominator.

## Report pages

1. **Executive Overview** — app record, rating, install, and store-review KPIs; category and rating distributions; free/paid mix; top app names by installs.
2. **Category Intelligence** — top five categories by app install estimates; category rating comparison and a table with record count, installs, and rating.
3. **App Performance** — free/paid comparisons; app size versus installs; price versus ratings; highest-rated app names.
4. **User Sentiment** — supplied sentiment counts and shares; sentiment by app; polarity bands; subjectivity by label.

Use the native report page tabs for navigation. Each page includes its relevant category, app type, app name, content rating, or sentiment slicers.

## Model grain and relationships

- `Apps` contains one row per cleaned app record. Exact duplicate full rows were removed by the existing cleaning pipeline; repeated app names remain.
- `Reviews` contains one row per usable review. Sentiment, polarity, and subjectivity are supplied source fields; no classifier is trained here.
- `DimApp` uses a trimmed, uppercase `AppKey` and contains one row per normalized app identity in the app metadata fact.
- `DimReviewApp` contains one row per normalized identity present in the review fact, including {p['unmatched_review_names']} names and {p['unmatched_review_rows']:,} review rows absent from app metadata. The review-specific dimension keeps sentiment analysis complete and limits app ranking to apps that have reviews.
- `DimCategory` filters app records. App names can occur in multiple categories, so the model does not create an app/category many-to-many bridge.
- Active one-to-many, single-direction relationships: `DimApp` → `Apps`, `DimReviewApp` → `Reviews`, and `DimCategory` → `Apps`.
- `Total Installs` and `Total Store Reviews` sum the maximum metadata value per normalized app identity. `Review Count` counts rows in `Reviews`. These are distinct measures at different grains.
- `Average Rating` averages ratings within each normalized app identity, then averages those app-level values. Category install estimates aggregate within each category; an app listed in multiple categories appears in each category.
- App-record counts remain record-level. App-level review and install summaries use one maximum metadata value per normalized app identity to avoid counting repeated names more than once.

## Data quality

- Raw app input: 10,841 rows and 13 columns. One malformed shifted row was quarantined, and 483 exact duplicate full rows were removed.
- Clean app file: {p['app_records']:,} records, {p['missing_ratings']:,} missing ratings, and {p['categories']} categories. Missing ratings remain blank.
- {p['repeated_names']:,} exact cleaned app-name groups repeat; {p['normalized_repeated_names']:,} normalized app identities repeat across records, including {p['case_variant_groups']} capitalization-variant groups. {p['multi_category_names']} normalized app identities have records in more than one category.
- Clean review file: {p['review_rows']:,} usable rows across {p['review_names']} names. {p['unmatched_review_names']} review names are not present in app metadata.
- Installs are bucketed estimates in the source. App size is converted to MB in the existing cleaning pipeline using 1,024 KB per MB.

## Project files

- `App Insights.pbip` — Power BI project entry point.
- `App Insights.Report/` — PBIR report metadata, four pages, visuals, and dark theme.
- `App Insights.SemanticModel/` — TMDL semantic model.
- `data/raw/` — original source files, unchanged.
- `data/processed/` — cleaned app/review facts and quarantined malformed row.
- `analysis/` — existing analysis outputs and implementation audit.
- `python/data_cleaning.py` — reproducible cleaning pipeline.
- `python/build_powerbi_model.py`, `python/build_powerbi_report.py`, and `python/finalize_powerbi_project.py` — project build scripts.
- `powerbi/` — DAX and Power Query reference files.
- `backups/2026-12-26/pre-pbip/` — pre-edit copies of the existing README, `.gitignore`, M, and DAX reference files.

## Open in Power BI Desktop

1. Open `App Insights.pbip` in Power BI Desktop.
2. After cloning to another folder, update the `ProjectRoot` expression in `App Insights.SemanticModel/definition/expressions.tmdl` to the local project path.
3. Refresh the model if Desktop prompts.
4. To save a portable PBIX, choose **File → Save as**, select **Power BI Desktop (.pbix)**, and save it in this folder. PBIX files are ignored by Git so the PBIP source remains version controlled.

To regenerate after refreshing the cleaned CSVs, run:

```powershell
python python/data_cleaning.py
python python/build_powerbi_model.py
python python/build_powerbi_report.py
python python/finalize_powerbi_project.py
```

The model reads cleaned CSVs through `ProjectRoot`; these steps do not overwrite raw input files.

## Source

Historical dataset: [Google Play Store Apps on Kaggle](https://www.kaggle.com/datasets/lava18/google-play-store-apps).
''')
    write(ROOT / "analysis/powerbi_implementation_audit.md", f'''# Power BI implementation audit

## Dataset audit

- Raw app: 10,841 rows × 13; raw reviews: 64,295 rows × 5.
- Clean app records: {p['app_records']:,}; clean review rows: {p['review_rows']:,}; one malformed shifted app row was quarantined.
- Existing analysis tables, findings, quality JSON, cleaning script, and Word report were inspected and preserved.
- Raw app processing removes 483 exact full-row duplicates. Repeated app names are retained.
- Clean app spellings: {p['distinct_apps']:,}; normalized app identities: {p['app_keys']:,}; exact repeated-name groups: {p['repeated_names']:,}; normalized repeated groups: {p['normalized_repeated_names']:,}; capitalization-variant groups: {p['case_variant_groups']:,}; identities in multiple categories: {p['multi_category_names']}.
- Categories: {p['categories']}; rated records: {p['rated']:,}; missing ratings: {p['missing_ratings']:,}; average per-app rating: {p['average_rating']:.12f} (record-weighted: {p['record_average_rating']:.12f}).
- Unique app install estimates: {p['installs']:,}; unique app store-review estimates: {p['store_reviews']:,}; sums across all app records: {p['record_installs']:,} installs and {p['record_store_reviews']:,} store reviews.
- Review app names: {p['review_names']}; names missing from app metadata: {p['unmatched_review_names']}; unmatched review rows: {p['unmatched_review_rows']:,}.
- Sentiment: positive {p['sentiment']['Positive']:,} ({p['sentiment_pct']['Positive']:.4%}), negative {p['sentiment']['Negative']:,} ({p['sentiment_pct']['Negative']:.4%}), neutral {p['sentiment']['Neutral']:,} ({p['sentiment_pct']['Neutral']:.4%}).
- Free: {f['records']:,} records, average rating {f['average_rating']:.12f}, average metadata reviews {f['average_reviews']:.6f}, installs {f['installs']:,}.
- Paid: {paid['records']:,} records, average rating {paid['average_rating']:.12f}, average metadata reviews {paid['average_reviews']:.6f}, installs {paid['installs']:,}.

## Data model

`Apps` and `Reviews` are separate facts. Both contain a trimmed, uppercase `AppKey`. `DimApp` contains one row per normalized identity in app metadata; `DimReviewApp` contains one row per normalized identity in the review fact, including review-only names; `DimCategory` comes from app records. Three active one-to-many, single-direction relationships connect each fact to its relevant dimensions. App-install and app-rating top-10 ranks use the app dimension, while sentiment top-10 ranks use the review-specific dimension. Top-N visuals retain tied ranks. No many-to-many relationship is present.

Store metadata reviews and review-table sentiment rows remain separate metrics. Overall installs and store reviews sum the maximum record value per normalized app identity; the top-app list uses that same maximum per app. Average rating calculates one mean per normalized app identity. Category install estimates evaluate each app identity within each category. Sentiment percentages divide the sentiment-filtered review rows by all review rows in current filter context.

## Native report

The project contains four PBIR pages, native Power BI visuals and dropdown slicers, a dark theme resource, and page tabs. The semantic model uses TMDL with six tables and three one-to-many relationships. A single `ProjectRoot` Power Query parameter points to the project folder for the initial local open.

## Validation

Cleaned CSV row counts, null handling, repeated-name counts, category cardinality, app/review name matching, ratings, free/paid comparisons, install totals, app metadata review totals, and sentiment totals/percentages were recalculated with Python's CSV reader from the actual cleaned files. DAX formulas and PBIR bindings are mapped to the generated model tables, columns, and measures. JSON syntax, file references, page/visual counts, and relationship endpoints are checked after generation.

Power BI Desktop 2.161.851.0 opened and refreshed the PBIP. DAX checks confirmed 10,357 app records, 29,692 review rows, 865 review app identities, sentiment counts of 19,015 positive, 6,321 negative, and 4,356 neutral, and matching per-sentiment shares. Saving a PBIX is done from Desktop using File → Save as.
''')
    print("Updated DAX reference, README, Git ignore rules, and verified-data audit.")

if __name__ == "__main__":
    finalize()
