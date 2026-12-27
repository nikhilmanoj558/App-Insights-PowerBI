# App Insights: Google Play Store Analytics

A native Power BI portfolio project using **PBIP**, **PBIR**, and **TMDL**. The four-page report covers executive overview, category intelligence, app performance, and user sentiment.

## Objective

Explore app reach, ratings, pricing, size, and the supplied review sentiment labels in a historical Google Play Store snapshot. Findings are descriptive; they do not establish causation or represent current Play Store conditions.

## Verified data snapshot

Values below were recalculated from the cleaned CSVs in this project.

| Measure | Verified value |
| --- | ---: |
| App records | 10,357 |
| Distinct source spellings in app records | 9,659 |
| Case-normalized app identities | 9,638 |
| App dimension identities across both facts | 9,687 |
| Categories | 33 |
| Rated app records | 8,892 |
| Average rating (one mean per normalized app identity) | 4.1738 |
| Total install estimates (maximum record per app identity) | 75,220,174,117 |
| Store review estimates (maximum record per app identity) | 2,089,152,847 |
| Usable review rows | 29,692 |
| Review rows whose app names are absent from metadata | 1,442 |

Supplied sentiment labels: **19,015 positive (64.04%)**, **6,321 negative (21.29%)**, and **4,356 neutral (14.67%)**. Shares use all usable review rows as the denominator.


## Dashboard Preview

### 1. Executive Overview
![Executive Overview](screenshots/executive-overview.png)

### 2. Category Intelligence
![Category Intelligence](screenshots/category-intelligence.png)

### 3. App Performance
![App Performance](screenshots/app-performance.png)

### 4. User Sentiment
![User Sentiment](screenshots/user-sentiment.png)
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
- `DimReviewApp` contains one row per normalized identity present in the review fact, including 49 names and 1,442 review rows absent from app metadata. The review-specific dimension keeps sentiment analysis complete and limits app ranking to apps that have reviews.
- `DimCategory` filters app records. App names can occur in multiple categories, so the model does not create an app/category many-to-many bridge.
- Active one-to-many, single-direction relationships: `DimApp` → `Apps`, `DimReviewApp` → `Reviews`, and `DimCategory` → `Apps`.
- `Total Installs` and `Total Store Reviews` sum the maximum metadata value per normalized app identity. `Review Count` counts rows in `Reviews`. These are distinct measures at different grains.
- `Average Rating` averages ratings within each normalized app identity, then averages those app-level values. Category install estimates aggregate within each category; an app listed in multiple categories appears in each category.
- App-record counts remain record-level. App-level review and install summaries use one maximum metadata value per normalized app identity to avoid counting repeated names more than once.

## Data quality

- Raw app input: 10,841 rows and 13 columns. One malformed shifted row was quarantined, and 483 exact duplicate full rows were removed.
- Clean app file: 10,357 records, 1,465 missing ratings, and 33 categories. Missing ratings remain blank.
- 523 exact cleaned app-name groups repeat; 538 normalized app identities repeat across records, including 17 capitalization-variant groups. 90 normalized app identities have records in more than one category.
- Clean review file: 29,692 usable rows across 865 names. 49 review names are not present in app metadata.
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
