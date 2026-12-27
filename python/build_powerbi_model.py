"""Generate the TMDL semantic model from the cleaned CSV data."""
from pathlib import Path
import json
import uuid

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "App Insights.SemanticModel"
DEF = MODEL / "definition"
TABLES = DEF / "tables"

MEASURES = [
    ("App Records", "COUNTROWS(Apps)", "#,0", "App overview"),
    ("Distinct Apps", "DISTINCTCOUNT(Apps[AppKey])", "#,0", "App overview"),
    ("Rated App Records", "CALCULATE([App Records], NOT ISBLANK(Apps[Rating]))", "#,0", "App overview"),
    ("Average Rating", "AVERAGEX(VALUES(DimApp[AppKey]), CALCULATE(AVERAGE(Apps[Rating])))", "0.00", "App overview"),
    ("High Rated App Records", "CALCULATE([App Records], Apps[Rating] >= 4)", "#,0", "App overview"),
    ("Total Installs", "SUMX(VALUES(DimApp[AppKey]), CALCULATE(MAX(Apps[Installs])))", "#,0", "App overview"),
    ("Total Store Reviews", "SUMX(VALUES(DimApp[AppKey]), CALCULATE(MAX(Apps[Reviews])))", "#,0", "App overview"),
    ("Average Store Reviews per App", "AVERAGEX(VALUES(DimApp[AppKey]), CALCULATE(MAX(Apps[Reviews])))", "#,0", "App overview"),
    ("Average App Size (MB)", "AVERAGE(Apps[Size_MB])", "0.0", "App overview"),
    ("Free App Records", 'CALCULATE([App Records], Apps[Type] = "Free")', "#,0", "Free vs paid"),
    ("Paid App Records", 'CALCULATE([App Records], Apps[Type] = "Paid")', "#,0", "Free vs paid"),
    ("Free App Share", "DIVIDE([Free App Records], [App Records])", "0.0%", "Free vs paid"),
    ("Paid App Share", "DIVIDE([Paid App Records], [App Records])", "0.0%", "Free vs paid"),
    ("Average Rating - Free", 'CALCULATE([Average Rating], Apps[Type] = "Free")', "0.00", "Free vs paid"),
    ("Average Rating - Paid", 'CALCULATE([Average Rating], Apps[Type] = "Paid")', "0.00", "Free vs paid"),
    ("Average Reviews by App Type", "AVERAGEX(VALUES(DimApp[AppKey]), CALCULATE(MAX(Apps[Reviews])))", "#,0", "Free vs paid"),
    ("App Install Estimate", "MAX(Apps[Installs])", "#,0", "App-level rankings"),
    ("App Install Rank", "RANKX(ALLSELECTED(DimApp[App]), [App Install Estimate], , DESC, DENSE)", "0", "App-level rankings"),
    ("Top 10 App Install Estimate", "IF([App Install Rank] <= 10, [App Install Estimate])", "#,0", "App-level rankings"),
    ("Top 10 Install App Rating", "IF([App Install Rank] <= 10, [Average Rating])", "0.00", "App-level rankings"),
    ("Top 10 Install App Reviews", "IF([App Install Rank] <= 10, CALCULATE(MAX(Apps[Reviews])))", "#,0", "App-level rankings"),
    ("App Rating Rank", "RANKX(FILTER(ALLSELECTED(DimApp[App]), NOT ISBLANK(CALCULATE([Average Rating]))), CALCULATE([Average Rating]), , DESC, DENSE)", "0", "App-level rankings"),
    ("Top 10 App Rating", "IF([App Rating Rank] <= 10, [Average Rating])", "0.00", "App-level rankings"),
    ("Top 10 Rated App Reviews", "IF([App Rating Rank] <= 10, CALCULATE(MAX(Apps[Reviews])))", "#,0", "App-level rankings"),
    ("Category Install Rank", "RANKX(ALLSELECTED(DimCategory[Category]), [Total Installs], , DESC, DENSE)", "0", "Category analysis"),
    ("Top 5 Category Installs", "IF([Category Install Rank] <= 5, [Total Installs])", "#,0", "Category analysis"),
    ("Category Record Rank", "RANKX(ALLSELECTED(DimCategory[Category]), [App Records], , DESC, DENSE)", "0", "Category analysis"),
    ("Top 10 Category Records", "IF([Category Record Rank] <= 10, [App Records])", "#,0", "Category analysis"),
    ("Review Count", "COUNTROWS(Reviews)", "#,0", "Sentiment"),
    ("Positive Review Count", 'CALCULATE([Review Count], Reviews[Sentiment] = "Positive")', "#,0", "Sentiment"),
    ("Negative Review Count", 'CALCULATE([Review Count], Reviews[Sentiment] = "Negative")', "#,0", "Sentiment"),
    ("Neutral Review Count", 'CALCULATE([Review Count], Reviews[Sentiment] = "Neutral")', "#,0", "Sentiment"),
    ("Positive Review %", "DIVIDE([Positive Review Count], CALCULATE([Review Count], REMOVEFILTERS(Reviews[Sentiment])))", "0.0%", "Sentiment"),
    ("Negative Review %", "DIVIDE([Negative Review Count], CALCULATE([Review Count], REMOVEFILTERS(Reviews[Sentiment])))", "0.0%", "Sentiment"),
    ("Neutral Review %", "DIVIDE([Neutral Review Count], CALCULATE([Review Count], REMOVEFILTERS(Reviews[Sentiment])))", "0.0%", "Sentiment"),
    ("Average Sentiment Polarity", "AVERAGE(Reviews[Sentiment_Polarity])", "0.00", "Sentiment"),
    ("Average Sentiment Subjectivity", "AVERAGE(Reviews[Sentiment_Subjectivity])", "0.00", "Sentiment"),
    ("App Review Count Rank", "RANKX(ALLSELECTED(DimReviewApp[App]), [Review Count], , DESC, DENSE)", "0", "Sentiment"),
    ("Top 10 App Review Count", "IF([App Review Count Rank] <= 10, [Review Count])", "#,0", "Sentiment"),
]

def write(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value.rstrip() + "\n", encoding="utf-8", newline="\n")

def column(name: str, dtype: str, source: str, hidden=False, key=False, sort=None) -> str:
    quote = lambda v: "'" + v.replace("'", "''") + "'" if any(c in v for c in " .") else v
    lines = [f"    column {quote(name)}", f"        dataType: {dtype}"]
    if key:
        lines.append("        isKey")
    if hidden:
        lines.append("        isHidden")
    source_text = '"' + source.replace('"', '""') + '"'
    lines.append(f"        sourceColumn: {source_text}")
    if sort:
        lines.append(f"        sortByColumn: {sort}")
    lines.append("        summarizeBy: none")
    return "\n".join(lines)

def table(name: str, columns: list[tuple], query: str, with_measures=False) -> str:
    lines = [f"table {name}", "", "    partition Import = m", "        mode: import", "        source ="]
    lines.extend("            " + part if part else "" for part in query.splitlines())
    lines.append("")
    for spec in columns:
        lines.extend([column(*spec), ""])
    if with_measures:
        for name, expression, fmt, folder in MEASURES:
            lines.extend([f"    measure '{name}' = {expression}", f'        formatString: "{fmt}"', f'        displayFolder: "{folder}"', ""])
    return "\n".join(lines).rstrip() + "\n"

def build() -> None:
    stale_measure_table = TABLES / "Measures.tmdl"
    if stale_measure_table.exists():
        stale_measure_table.unlink()
    app = [
        "let",
        "    Source = Csv.Document(File.Contents(ProjectRoot & \"/data/processed/googleplaystore_clean.csv\"), [Delimiter = \",\", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),",
        "    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),",
        "    Types = Table.TransformColumnTypes(Headers, {{\"App\", type text}, {\"Category\", type text}, {\"Rating\", type number}, {\"Reviews\", Int64.Type}, {\"Size\", type text}, {\"Installs\", Int64.Type}, {\"Type\", type text}, {\"Price\", type number}, {\"Content Rating\", type text}, {\"Genres\", type text}, {\"Last Updated\", type date}, {\"Current Ver\", type text}, {\"Android Ver\", type text}, {\"Size_MB\", type number}}, \"en-US\"),",
        "    NormalizedType = Table.TransformColumns(Types, {{\"Type\", each if _ = null or Text.Trim(_) = \"\" then \"Unknown\" else Text.Proper(Text.Trim(_)), type text}}),",
        "    AppKey = Table.AddColumn(NormalizedType, \"AppKey\", each Text.Upper(Text.Trim([App])), type text),",
        "    AppRecordID = Table.AddIndexColumn(AppKey, \"AppRecordID\", 1, 1, Int64.Type),",
        "    RatingBand = Table.AddColumn(AppRecordID, \"RatingBand\", each if [Rating] = null then \"Unrated\" else if [Rating] = 5 then \"5.0\" else Text.From(Number.RoundDown([Rating])) & \".0 to \" & Text.From(Number.RoundDown([Rating])) & \".9\", type text),",
        "    RatingBandSort = Table.AddColumn(RatingBand, \"RatingBandSort\", each if [Rating] = null then 0 else Number.RoundDown([Rating]), Int64.Type)",
        "in",
        "    RatingBandSort",
    ]
    reviews = [
        "let",
        "    Source = Csv.Document(File.Contents(ProjectRoot & \"/data/processed/googleplaystore_reviews_clean.csv\"), [Delimiter = \",\", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),",
        "    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),",
        "    Types = Table.TransformColumnTypes(Headers, {{\"App\", type text}, {\"Translated_Review\", type text}, {\"Sentiment\", type text}, {\"Sentiment_Polarity\", type number}, {\"Sentiment_Subjectivity\", type number}}, \"en-US\"),",
        "    CleanText = Table.TransformColumns(Types, {{\"Translated_Review\", each if _ = null then null else Text.Trim(_), type text}, {\"Sentiment\", each if _ = null then null else Text.Proper(Text.Trim(_)), type text}}),",
        "    AppKey = Table.AddColumn(CleanText, \"AppKey\", each Text.Upper(Text.Trim([App])), type text),",
        "    PolarityBand = Table.AddColumn(AppKey, \"PolarityBand\", each if [Sentiment_Polarity] = null then \"Unknown\" else if [Sentiment_Polarity] <= -0.5 then \"Strong negative\" else if [Sentiment_Polarity] < 0 then \"Negative\" else if [Sentiment_Polarity] = 0 then \"Neutral\" else if [Sentiment_Polarity] < 0.5 then \"Positive\" else \"Strong positive\", type text),",
        "    PolarityBandSort = Table.AddColumn(PolarityBand, \"PolarityBandSort\", each if [PolarityBand] = \"Strong negative\" then 1 else if [PolarityBand] = \"Negative\" then 2 else if [PolarityBand] = \"Neutral\" then 3 else if [PolarityBand] = \"Positive\" then 4 else if [PolarityBand] = \"Strong positive\" then 5 else 0, Int64.Type)",
        "in",
        "    PolarityBandSort",
    ]
    dim_app = ["let", "    AppsOnly = Table.SelectColumns(Apps, {\"App\", \"AppKey\"}),", "    Grouped = Table.Group(AppsOnly, {\"AppKey\"}, {{\"App\", each List.Min([App]), type text}}),", "    Sorted = Table.Sort(Grouped, {{\"App\", Order.Ascending}})", "in", "    Sorted"]
    dim_review_app = ["let", "    ReviewsOnly = Table.SelectColumns(Reviews, {\"App\", \"AppKey\"}),", "    Grouped = Table.Group(ReviewsOnly, {\"AppKey\"}, {{\"App\", each List.Min([App]), type text}}),", "    Sorted = Table.Sort(Grouped, {{\"App\", Order.Ascending}})", "in", "    Sorted"]
    dim_category = ["let", "    Categories = Table.Distinct(Table.SelectColumns(Apps, {\"Category\"})),", "    Sorted = Table.Sort(Categories, {{\"Category\", Order.Ascending}})", "in", "    Sorted"]
    app_columns = [
        ("App", "string", "App", True, False, None), ("AppKey", "string", "AppKey", True, False, None), ("Category", "string", "Category", False, False, None),
        ("Rating", "double", "Rating", False, False, None), ("Reviews", "int64", "Reviews", False, False, None),
        ("Size", "string", "Size", True, False, None), ("Installs", "int64", "Installs", False, False, None),
        ("Type", "string", "Type", False, False, None), ("Price", "double", "Price", False, False, None),
        ("Content Rating", "string", "Content Rating", False, False, None), ("Genres", "string", "Genres", True, False, None),
        ("Last Updated", "dateTime", "Last Updated", True, False, None), ("Current Ver", "string", "Current Ver", True, False, None),
        ("Android Ver", "string", "Android Ver", True, False, None), ("Size_MB", "double", "Size_MB", False, False, None),
        ("AppRecordID", "int64", "AppRecordID", True, False, None), ("RatingBand", "string", "RatingBand", False, False, "RatingBandSort"),
        ("RatingBandSort", "int64", "RatingBandSort", True, False, None),
    ]
    review_columns = [
        ("App", "string", "App", True, False, None), ("AppKey", "string", "AppKey", True, False, None), ("Translated_Review", "string", "Translated_Review", True, False, None),
        ("Sentiment", "string", "Sentiment", False, False, None), ("Sentiment_Polarity", "double", "Sentiment_Polarity", False, False, None),
        ("Sentiment_Subjectivity", "double", "Sentiment_Subjectivity", False, False, None),
        ("PolarityBand", "string", "PolarityBand", False, False, "PolarityBandSort"), ("PolarityBandSort", "int64", "PolarityBandSort", True, False, None),
    ]
    write(MODEL / "definition.pbism", json.dumps({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.2", "settings": {"qnaEnabled": False}}, indent=2))
    write(DEF / "database.tmdl", "database Model\n    compatibilityLevel: 1600")
    write(DEF / "model.tmdl", "model Model\n    culture: en-US\n    sourceQueryCulture: en-US\n    defaultPowerBIDataSourceVersion: powerBI_V3")
    project_root = str(ROOT).replace("\\", "/")
    write(DEF / "expressions.tmdl", f'expression ProjectRoot = "{project_root}" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]')
    rels = []
    for relation, fact, fact_col, dim, dim_col in [("AppsToDimApp", "Apps", "AppKey", "DimApp", "AppKey"), ("ReviewsToDimReviewApp", "Reviews", "AppKey", "DimReviewApp", "AppKey"), ("AppsToDimCategory", "Apps", "Category", "DimCategory", "Category")]:
        rels += [f"relationship {uuid.uuid5(uuid.NAMESPACE_DNS, 'AppInsights-' + relation)}", f"    fromColumn: {fact}.{fact_col}", f"    toColumn: {dim}.{dim_col}", "    fromCardinality: many", "    toCardinality: one", "    crossFilteringBehavior: oneDirection", ""]
    write(DEF / "relationships.tmdl", "\n".join(rels))
    write(TABLES / "Apps.tmdl", table("Apps", app_columns, "\n".join(app)))
    write(TABLES / "Reviews.tmdl", table("Reviews", review_columns, "\n".join(reviews)))
    write(TABLES / "DimApp.tmdl", table("DimApp", [("App", "string", "App", False, False, None), ("AppKey", "string", "AppKey", True, True, None)], "\n".join(dim_app)))
    write(TABLES / "DimReviewApp.tmdl", table("DimReviewApp", [("App", "string", "App", False, False, None), ("AppKey", "string", "AppKey", True, True, None)], "\n".join(dim_review_app)))
    write(TABLES / "DimCategory.tmdl", table("DimCategory", [("Category", "string", "Category", False, True, None)], "\n".join(dim_category)))
    write(TABLES / "Metrics.tmdl", table("Metrics", [("MeasureTable", "string", "MeasureTable", True, False, None)], '#table(type table [MeasureTable = text], {{"Metrics"}})', True))
    print("Created TMDL semantic model with 6 tables, 3 one-to-many relationships and 39 DAX measures.")

if __name__ == "__main__":
    build()
