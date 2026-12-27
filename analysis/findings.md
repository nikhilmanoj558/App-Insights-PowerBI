
# Analysis notes and findings

## Dataset quality
- Raw app dataset: **10,841 rows × 13 columns**.
- One malformed shifted record was quarantined because its Category field is numeric (`1.9`) and subsequent fields are misaligned.
- Exact duplicate full rows removed: **483**.
- Repeated App names were **not** removed: app names can recur with differing attributes/records.
- Missing ratings retained as null; no average imputation was used.
- `Size_MB` converts M to MB and K to MB (1 MB = 1024 KB); “Varies with device” stays null.
- Installs and Price were converted to numeric values.

## Core results
- Clean app records: **10,357**
- Unique categories: **33**
- Average available rating: **4.19**
- Missing ratings: **1,465**
- Pearson correlation between installs and rating (row-level): **0.051**. This is descriptive, not causal.

## Highest-install categories
| Category           |   app_records |   avg_rating |   total_installs |   avg_size_mb |
|:-------------------|--------------:|-------------:|-----------------:|--------------:|
| GAME               |          1121 |      4.28128 |      3.1544e+10  |      44.1268  |
| COMMUNICATION      |           366 |      4.15147 |      2.41523e+10 |      11.6573  |
| SOCIAL             |           280 |      4.25492 |      1.25139e+10 |      16.8756  |
| PRODUCTIVITY       |           407 |      4.2018  |      1.24631e+10 |      12.8716  |
| TOOLS              |           843 |      4.04741 |      1.14528e+10 |       8.77034 |
| FAMILY             |          1943 |      4.19115 |      1.00417e+10 |      27.9302  |
| PHOTOGRAPHY        |           322 |      4.18289 |      9.72125e+09 |      16.832   |
| TRAVEL_AND_LOCAL   |           237 |      4.09415 |      6.36189e+09 |      24.516   |
| VIDEO_PLAYERS      |           175 |      4.06375 |      6.222e+09   |      16.0844  |
| NEWS_AND_MAGAZINES |           264 |      4.1285  |      5.39322e+09 |      12.6464  |

## Free vs paid
| Type   |   app_records |   avg_rating |   avg_reviews |   total_installs |
|:-------|--------------:|-------------:|--------------:|-----------------:|
| Free   |          9591 |      4.18243 |      437374   |      1.46563e+11 |
| Paid   |           765 |      4.2615  |       11900.6 |      6.92259e+07 |

## Rating by install band
| Install_Band   |    mean |   count |
|:---------------|--------:|--------:|
| <1K            | 4.34538 |     639 |
| 1K–9.9K        | 4.04724 |    1124 |
| 10K–99.9K      | 4.04052 |    1451 |
| 100K–999.9K    | 4.13216 |    1626 |
| 1M–9.9M        | 4.22527 |    2169 |
| 10M–99.9M      | 4.32037 |    1404 |
| 100M+          | 4.38559 |     479 |

## Review sentiment
The review file includes pre-labelled sentiment and polarity/subjectivity fields. This project reports the supplied labels; it does not claim to train a new sentiment classifier.
| Sentiment   |   review_count |
|:------------|---------------:|
| Positive    |          19015 |
| Negative    |           6321 |
| Neutral     |           4356 |

## Interpretation cautions
- Installs are bucketed estimates in the source (e.g., 1,000+), not exact download counts.
- App records are not necessarily one row per unique app; report both record counts and distinct app counts.
- Average ratings should be interpreted alongside review counts because a small number of reviews can make an average unstable.
- This historical Kaggle snapshot is not current Google Play Store market data.
