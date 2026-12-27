# Power BI implementation audit

## Dataset audit

- Raw app: 10,841 rows × 13; raw reviews: 64,295 rows × 5.
- Clean app records: 10,357; clean review rows: 29,692; one malformed shifted app row was quarantined.
- Existing analysis tables, findings, quality JSON, cleaning script, and Word report were inspected and preserved.
- Raw app processing removes 483 exact full-row duplicates. Repeated app names are retained.
- Clean app spellings: 9,659; normalized app identities: 9,638; exact repeated-name groups: 523; normalized repeated groups: 538; capitalization-variant groups: 17; identities in multiple categories: 90.
- Categories: 33; rated records: 8,892; missing ratings: 1,465; average per-app rating: 4.173841687042 (record-weighted: 4.187876743140).
- Unique app install estimates: 75,220,174,117; unique app store-review estimates: 2,089,152,847; sums across all app records: 146,631,914,527 installs and 4,203,954,052 store reviews.
- Review app names: 865; names missing from app metadata: 49; unmatched review rows: 1,442.
- Sentiment: positive 19,015 (64.0408%), negative 6,321 (21.2886%), neutral 4,356 (14.6706%).
- Free: 9,591 records, average rating 4.166821659412, average metadata reviews 234337.650388, installs 75,162,835,336.
- Paid: 765 records, average rating 4.260797342193, average metadata reviews 8759.187251, installs 57,349,881.

## Data model

`Apps` and `Reviews` are separate facts. Both contain a trimmed, uppercase `AppKey`. `DimApp` contains one row per normalized identity in app metadata; `DimReviewApp` contains one row per normalized identity in the review fact, including review-only names; `DimCategory` comes from app records. Three active one-to-many, single-direction relationships connect each fact to its relevant dimensions. App-install and app-rating top-10 ranks use the app dimension, while sentiment top-10 ranks use the review-specific dimension. Top-N visuals retain tied ranks. No many-to-many relationship is present.

Store metadata reviews and review-table sentiment rows remain separate metrics. Overall installs and store reviews sum the maximum record value per normalized app identity; the top-app list uses that same maximum per app. Average rating calculates one mean per normalized app identity. Category install estimates evaluate each app identity within each category. Sentiment percentages divide the sentiment-filtered review rows by all review rows in current filter context.

## Native report

The project contains four PBIR pages, native Power BI visuals and dropdown slicers, a dark theme resource, and page tabs. The semantic model uses TMDL with six tables and three one-to-many relationships. A single `ProjectRoot` Power Query parameter points to the project folder for the initial local open.

## Validation

Cleaned CSV row counts, null handling, repeated-name counts, category cardinality, app/review name matching, ratings, free/paid comparisons, install totals, app metadata review totals, and sentiment totals/percentages were recalculated with Python's CSV reader from the actual cleaned files. DAX formulas and PBIR bindings are mapped to the generated model tables, columns, and measures. JSON syntax, file references, page/visual counts, and relationship endpoints are checked after generation.

Power BI Desktop 2.161.851.0 opened and refreshed the PBIP. DAX checks confirmed 10,357 app records, 29,692 review rows, 865 review app identities, sentiment counts of 19,015 positive, 6,321 negative, and 4,356 neutral, and matching per-sentiment shares. Saving a PBIX is done from Desktop using File → Save as.
