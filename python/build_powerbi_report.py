"""Create the four-page PBIR report and PBIP entry-point files."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "App Insights.Report"
DEF = REPORT / "definition"
PROJECT_NAME = "App Insights"
SCHEMAS = {
    "project": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
    "pbir": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
    "report": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json",
    "page": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json",
    "pages": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
    "version": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
    "visual": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.13.0/schema.json",
}
MEASURE_TABLE = "Metrics"
AGGREGATION_NAMES = {0: "Sum", 1: "Average", 2: "Count", 3: "Min", 4: "Max", 5: "CountNonNull"}

def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def column(table: str, name: str) -> dict:
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}}

def model_measure(name: str) -> dict:
    return {"Measure": {"Expression": {"SourceRef": {"Entity": MEASURE_TABLE}}, "Property": name}}

def projection(expression: dict, reference: str, active: bool = False) -> dict:
    item = {"field": expression, "queryRef": reference}
    if active:
        item["active"] = True
    return item

def col_projection(table: str, name: str, active: bool = True) -> dict:
    item = projection(column(table, name), f"{table}.{name}", active)
    item["nativeQueryRef"] = name
    return item

def measure_projection(name: str) -> dict:
    item = projection(model_measure(name), f"{MEASURE_TABLE}.{name}")
    item["nativeQueryRef"] = name
    return item

def role(*items: dict) -> dict:
    return {"projections": list(items)}

def title_object(label: str) -> dict:
    text = "'" + label.replace("'", "''") + "'"
    return {"title": [{"properties": {"text": {"expr": {"Literal": {"Value": text}}}}}]}

def visual(name: str, kind: str, position: tuple[int, int, int, int], query: dict | None = None, label: str | None = None, sort: str | None = None) -> dict:
    x, y, width, height = position
    spec = {"visualType": kind, "drillFilterOtherVisuals": True}
    if query is not None:
        spec["query"] = {"queryState": query}
        if sort:
            spec["query"]["sortDefinition"] = {"sort": [{"field": model_measure(sort), "direction": "Descending"}], "isDefaultSort": True}
    if label:
        spec["visualContainerObjects"] = title_object(label)
    return {
        "$schema": SCHEMAS["visual"],
        "name": name,
        "position": {"x": x, "y": y, "z": 1000 + x + y * 10, "width": width, "height": height, "tabOrder": 1000 + x + y * 10},
        "visual": spec,
    }

def chart(table: str, category: str, value: str, label: str, position: tuple[int, int, int, int], kind: str = "clusteredBarChart", series: tuple[str, str] | None = None, sort: str | None = None) -> dict:
    query = {"Category": role(col_projection(table, category)), "Y": role(measure_projection(value))}
    if series:
        query["Series"] = role(col_projection(*series))
    name = "_".join("".join(char for char in word if char.isalnum()) for word in label.split()).strip("_")
    return visual(name, kind, position, query, label, sort)

def card(name: str, measure_name: str, label: str, position: tuple[int, int, int, int]) -> dict:
    return visual(name, "card", position, {"Values": role(measure_projection(measure_name))}, label)

def slicer(name: str, table: str, field: str, label: str, position: tuple[int, int, int, int]) -> dict:
    x, y, width, height = position
    item = visual(name, "slicer", (x, y, width, max(height, 80)), {"Values": role(col_projection(table, field))}, label)
    item["visual"]["objects"] = {
        "data": [{"properties": {"mode": {"expr": {"Literal": {"Value": "'Dropdown'"}}}}}]
    }
    return item

def table_visual(name: str, label: str, position: tuple[int, int, int, int], fields: list[tuple[str | None, str]], sort: str | None = None, column_widths: dict[str, int] | None = None) -> dict:
    projections = [measure_projection(field) if table is None else col_projection(table, field, False) for table, field in fields]
    item = visual(name, "tableEx", position, {"Values": role(*projections)}, label, sort)
    if column_widths:
        item["visual"]["objects"] = {
            "columnWidth": [
                {
                    "properties": {"value": {"expr": {"Literal": {"Value": f"{width}D"}}}},
                    "selector": {"metadata": metadata},
                }
                for metadata, width in column_widths.items()
            ]
        }
    return item

def agg(table: str, field: str, function: int) -> dict:
    return {"Aggregation": {"Expression": column(table, field), "Function": function}}

def scatter(name: str, x_field: str, y_field: str, x_fn: int, y_fn: int, label: str, position: tuple[int, int, int, int]) -> dict:
    query = {
        "Category": role(col_projection("Apps", "AppRecordID")),
        "X": role({**projection(agg("Apps", x_field, x_fn), f"{AGGREGATION_NAMES[x_fn]}(Apps.{x_field})"), "nativeQueryRef": f"{AGGREGATION_NAMES[x_fn]} of {x_field}"}),
        "Y": role({**projection(agg("Apps", y_field, y_fn), f"{AGGREGATION_NAMES[y_fn]}(Apps.{y_field})"), "nativeQueryRef": f"{AGGREGATION_NAMES[y_fn]} of {y_field}"}),
    }
    return visual(name, "scatterChart", position, query, label)

def add_page(name: str, label: str, visuals: list[dict]) -> None:
    folder = DEF / "pages" / name
    write_json(folder / "page.json", {
        "$schema": SCHEMAS["page"], "name": name, "displayName": label,
        "displayOption": "FitToPage", "height": 720, "width": 1280,
        "objects": {"background": [{"properties": {
            "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#081421'"}}}}},
            "transparency": {"expr": {"Literal": {"Value": "0D"}}},
        }}]},
    })
    for item in visuals:
        write_json(folder / "visuals" / item["name"] / "visual.json", item)

def build() -> None:
    pages = [
        ("ExecutiveOverview", "Executive Overview", [
            card("KPI_App_Records", "App Records", "App records", (24, 32, 292, 96)),
            card("KPI_Average_Rating", "Average Rating", "Average rating", (328, 32, 292, 96)),
            card("KPI_Total_Installs", "Total Installs", "Total installs", (632, 32, 292, 96)),
            card("KPI_Store_Reviews", "Total Store Reviews", "Store reviews", (936, 32, 320, 96)),
            slicer("Slicer_Category", "DimCategory", "Category", "Category", (24, 140, 370, 72)),
            slicer("Slicer_App_Type", "Apps", "Type", "App type", (410, 140, 370, 72)),
            slicer("Slicer_Content_Rating", "Apps", "Content Rating", "Content rating", (796, 140, 460, 72)),
            chart("DimCategory", "Category", "Top 10 Category Records", "App records by category | top 10", (24, 232, 544, 220), sort="Top 10 Category Records"),
            chart("Apps", "RatingBand", "App Records", "Ratings distribution | includes unrated records", (584, 232, 336, 220), "clusteredColumnChart"),
            chart("Apps", "Type", "App Records", "Free versus paid app records", (936, 232, 320, 220), "donutChart"),
            table_visual("Top_Installed_Apps", "Top installed apps | top 10 ranks, ties retained", (24, 472, 1232, 220), [("DimApp", "App"), (None, "Top 10 App Install Estimate"), (None, "Top 10 Install App Rating"), (None, "Top 10 Install App Reviews")], "Top 10 App Install Estimate"),
        ]),
        ("CategoryIntelligence", "Category Intelligence", [
            slicer("Slicer_Category", "DimCategory", "Category", "Category filter", (24, 24, 600, 64)),
            slicer("Slicer_App_Type", "Apps", "Type", "App type", (648, 24, 608, 64)),
            chart("DimCategory", "Category", "Top 5 Category Installs", "Top five categories | installs", (24, 104, 600, 548), sort="Top 5 Category Installs"),
            chart("DimCategory", "Category", "Average Rating", "Average rating by category", (648, 104, 608, 260), sort="Average Rating"),
            table_visual("Category_Comparison_Table", "Category comparison | records, installs, rating", (648, 384, 608, 268), [("DimCategory", "Category"), (None, "App Records"), (None, "Total Installs"), (None, "Average Rating")], "Total Installs"),
        ]),
        ("AppPerformance", "App Performance", [
            slicer("Slicer_App_Type", "Apps", "Type", "App type", (24, 24, 300, 64)),
            slicer("Slicer_Category", "DimCategory", "Category", "Category", (340, 24, 300, 64)),
            slicer("Slicer_App", "DimApp", "App", "App name", (656, 24, 600, 64)),
            chart("Apps", "Type", "Average Reviews by App Type", "Average store reviews by app type", (24, 104, 392, 232), "clusteredColumnChart", sort="Average Reviews by App Type"),
            chart("Apps", "Type", "Average Rating", "Average rating by app type", (432, 104, 392, 232), "clusteredColumnChart", sort="Average Rating"),
            table_visual("Highest_Rated_Apps", "Highest-rated apps | top 10 ranks, ties retained", (840, 104, 416, 232), [("DimApp", "App"), (None, "Top 10 App Rating"), (None, "Top 10 Rated App Reviews")], "Top 10 App Rating", {"DimApp.App": 170, "Metrics.Top 10 App Rating": 105, "Metrics.Top 10 Rated App Reviews": 115}),
            scatter("App_Size_vs_Installs", "Size_MB", "Installs", 1, 0, "App size versus installs | one point per app record", (24, 352, 600, 320)),
            scatter("Price_vs_Rating", "Price", "Rating", 1, 1, "Price versus rating | one point per app record", (640, 352, 616, 320)),
        ]),
        ("UserSentiment", "User Sentiment", [
            slicer("Slicer_App", "DimReviewApp", "App", "App name", (24, 24, 600, 64)),
            slicer("Slicer_Sentiment", "Reviews", "Sentiment", "Sentiment", (648, 24, 608, 64)),
            card("KPI_Positive_Count", "Positive Review Count", "Positive reviews", (24, 104, 192, 72)),
            card("KPI_Negative_Count", "Negative Review Count", "Negative reviews", (224, 104, 192, 72)),
            card("KPI_Neutral_Count", "Neutral Review Count", "Neutral reviews", (424, 104, 192, 72)),
            card("KPI_Positive_Percent", "Positive Review %", "Positive share", (664, 104, 192, 72)),
            card("KPI_Negative_Percent", "Negative Review %", "Negative share", (864, 104, 192, 72)),
            card("KPI_Neutral_Percent", "Neutral Review %", "Neutral share", (1064, 104, 192, 72)),
            visual("Sentiment_by_App", "barChart", (24, 192, 616, 464), {
                "Category": role(col_projection("DimReviewApp", "App")),
                "Series": role(col_projection("Reviews", "Sentiment")),
                "Y": role(measure_projection("Top 10 App Review Count")),
            }, "Sentiment by app | top 10 ranks per sentiment, ties retained", "Top 10 App Review Count"),
            chart("Reviews", "PolarityBand", "Review Count", "Sentiment polarity distribution", (656, 192, 288, 464), "clusteredColumnChart"),
            chart("Reviews", "Sentiment", "Average Sentiment Subjectivity", "Average subjectivity by sentiment", (960, 192, 296, 464), "clusteredColumnChart"),
        ]),
    ]
    for name, label, visuals in pages:
        add_page(name, label, visuals)
    write_json(DEF / "pages" / "pages.json", {
        "$schema": SCHEMAS["pages"], "pageOrder": [page[0] for page in pages], "activePageName": "ExecutiveOverview",
    })
    write_json(DEF / "version.json", {"$schema": SCHEMAS["version"], "version": "2.0.0"})
    theme_name = "App Insights Dark"
    theme_file_name = "AppInsightsDark-v2.json"
    theme_path = REPORT / "StaticResources" / "RegisteredResources" / theme_file_name
    old_theme_path = REPORT / "StaticResources" / "RegisteredResources" / "AppInsightsDark.json"
    if old_theme_path.exists():
        old_theme_path.unlink()
    solid = lambda color: {"solid": {"color": color}}
    axis_style = {
        "categoryAxis": [{"labelColor": solid("#B9CADA"), "titleColor": solid("#EAF2FA"), "fontFamily": "Segoe UI", "fontSize": 9}],
        "valueAxis": [{"labelColor": solid("#B9CADA"), "titleColor": solid("#EAF2FA"), "gridlineColor": solid("#294158"), "fontFamily": "Segoe UI", "fontSize": 9}],
        "legend": [{"labelColor": solid("#C9D8E5"), "fontFamily": "Segoe UI", "fontSize": 9}],
    }
    visual_styles = {
        "*": {"*": {
            "background": [{"show": True, "color": solid("#102236"), "transparency": 0}],
            "border": [{"show": True, "color": solid("#203A53"), "width": 1, "radius": 8}],
            "title": [{"show": True, "fontColor": solid("#EAF2FA"), "fontFamily": "Segoe UI Semibold", "fontSize": 12}],
            "padding": [{"left": 8, "top": 6, "right": 8, "bottom": 6}],
        }},
        "card": {"*": {
            "labels": [{"color": solid("#EAF2FA"), "fontFamily": "Segoe UI Semibold", "fontSize": 24, "bold": True}],
            "categoryLabels": [{"color": solid("#AFC2D3"), "fontFamily": "Segoe UI", "fontSize": 10}],
        }},
        "slicer": {"*": {
            "header": [{"fontColor": solid("#EAF2FA"), "fontFamily": "Segoe UI Semibold", "textSize": 10}],
            "items": [{"fontColor": solid("#EAF2FA"), "fontFamily": "Segoe UI", "textSize": 10, "padding": 4}],
        }},
    }
    for visual_type in ("barChart", "columnChart", "clusteredBarChart", "clusteredColumnChart"):
        visual_styles[visual_type] = {"*": {**axis_style, "labels": [{"color": solid("#EAF2FA"), "fontFamily": "Segoe UI", "fontSize": 9}]}}
    visual_styles["donutChart"] = {"*": {
        "legend": axis_style["legend"],
        "labels": [{"color": solid("#EAF2FA"), "fontFamily": "Segoe UI", "fontSize": 9, "labelStyle": "Category, percent of total"}],
    }}
    visual_styles["scatterChart"] = {"*": {
        **axis_style,
        "bubbles": [{"bubbleSize": 12, "preventOverflow": True, "markerRangeType": "auto"}],
    }}
    visual_styles["tableEx"] = {"*": {
        "columnHeaders": [{"fontColor": solid("#EAF2FA"), "backColor": solid("#17304A"), "fontFamily": "Segoe UI Semibold", "fontSize": 9, "bold": True}],
        "values": [{"fontColorPrimary": solid("#EAF2FA"), "fontColorSecondary": solid("#D0DCE7"), "backColorPrimary": solid("#102236"), "backColorSecondary": solid("#142A40"), "fontFamily": "Segoe UI", "fontSize": 9}],
        "grid": [{"gridHorizontal": True, "gridHorizontalColor": solid("#203A53"), "gridHorizontalWeight": 1, "gridVertical": False, "rowPadding": 5}],
    }}
    write_json(theme_path, {
        "$schema": "https://raw.githubusercontent.com/microsoft/powerbi-desktop-samples/main/Report%20Theme%20JSON%20Schema/reportThemeSchema-2.160.json",
        "name": theme_name,
        "dataColors": ["#20C4E8", "#4C8DFF", "#41D6B1", "#F5B84B", "#F06B7B", "#A88BFA", "#83A6C7", "#46B8A8"],
        "background": "#081421", "foreground": "#EAF2FA", "firstLevelElements": "#EAF2FA",
        "secondLevelElements": "#B9CADA", "thirdLevelElements": "#8299AC", "fourthLevelElements": "#60778B",
        "backgroundLight": "#102236", "backgroundNeutral": "#203A53", "backgroundDark": "#06101A",
        "foregroundNeutralSecondary": "#B9CADA", "foregroundNeutralTertiary": "#8299AC",
        "shapeStroke": "#294158", "disabledText": "#60778B", "tableAccent": "#20C4E8",
        "good": "#41D6B1", "neutral": "#F5B84B", "bad": "#F06B7B",
        "textClasses": {
            "callout": {"fontFace": "Segoe UI Semibold", "fontSize": 24, "color": "#EAF2FA"},
            "title": {"fontFace": "Segoe UI Semibold", "fontSize": 12, "color": "#EAF2FA"},
            "header": {"fontFace": "Segoe UI Semibold", "fontSize": 11, "color": "#EAF2FA"},
            "label": {"fontFace": "Segoe UI", "fontSize": 10, "color": "#B9CADA"},
        },
        "visualStyles": visual_styles,
    })
    theme_version = {"visual": "2.13.0", "page": "2.1.0", "report": "3.3.0"}
    write_json(DEF / "report.json", {
        "$schema": SCHEMAS["report"],
        "themeCollection": {
            "baseTheme": {"name": "CY24SU10", "reportVersionAtImport": theme_version, "type": "SharedResources"},
            "customTheme": {"name": theme_file_name, "reportVersionAtImport": theme_version, "type": "RegisteredResources"},
        },
        "resourcePackages": [{"name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": theme_file_name, "path": theme_file_name, "type": "CustomTheme"}]}],
    })
    write_json(REPORT / "definition.pbir", {
        "$schema": SCHEMAS["pbir"], "version": "4.0", "datasetReference": {"byPath": {"path": "../App Insights.SemanticModel"}},
    })
    write_json(ROOT / "App Insights.pbip", {
        "$schema": SCHEMAS["project"], "version": "1.0", "artifacts": [{"report": {"path": "App Insights.Report"}}], "settings": {"enableAutoRecovery": True},
    })
    print("Created PBIP entry point and four PBIR report pages.")

if __name__ == "__main__":
    build()
