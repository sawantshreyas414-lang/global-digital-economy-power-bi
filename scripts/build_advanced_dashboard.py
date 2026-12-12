"""Build a three-page Power BI report definition inside the portfolio PBIX.

The script preserves the embedded semantic model and replaces the draft report
canvas with an executive overview, trends page, and data-quality page.
"""

from __future__ import annotations

import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Global_Digital_Economy_Analytics.pbix"
OUTPUT = ROOT / "Global_Digital_Economy_Analytics_Advanced.pbix"

TABLE = "digital_economy_analytics"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.12.0/schema.json"


def literal(value: str) -> dict:
    return {"expr": {"Literal": {"Value": value}}}


def column(name: str) -> dict:
    return {
        "Column": {
            "Expression": {"SourceRef": {"Entity": TABLE}},
            "Property": name,
        }
    }


def measure(name: str) -> dict:
    return {
        "Measure": {
            "Expression": {"SourceRef": {"Entity": TABLE}},
            "Property": name,
        }
    }


def projection(field: dict, query_ref: str, native_ref: str, active: bool = False) -> dict:
    item = {"field": field, "queryRef": query_ref, "nativeQueryRef": native_ref}
    if active:
        item["active"] = True
    return item


def position(x: int, y: int, width: int, height: int, z: int, tab: int) -> dict:
    return {"x": x, "y": y, "z": z, "width": width, "height": height, "tabOrder": tab}


def title_box(name: str, text: str, y: int = 24, size: int = 26, subtitle: bool = False) -> dict:
    return {
        "$schema": SCHEMA,
        "name": name,
        "position": position(48, y, 1824, 62 if not subtitle else 44, 1000, 0),
        "visual": {
            "visualType": "textbox",
            "objects": {
                "general": [
                    {
                        "properties": {
                            "paragraphs": [
                                {
                                    "textRuns": [
                                        {
                                            "value": text,
                                            "textStyle": {
                                                "fontSize": f"{size}pt",
                                                "fontFace": "Segoe UI",
                                                "fontWeight": "bold" if not subtitle else "normal",
                                                "color": "#123B5D" if not subtitle else "#4F6474",
                                            },
                                        }
                                    ]
                                }
                            ]
                        }
                    }
                ]
            },
            "drillFilterOtherVisuals": True,
        },
    }


def container_title(text: str) -> dict:
    return {
        "title": [
            {
                "properties": {
                    "show": literal("true"),
                    "text": literal(f"'{text}'"),
                    "fontSize": literal("12D"),
                    "bold": literal("true"),
                    "fontColor": {"solid": {"color": literal("'#123B5D'")}},
                }
            }
        ],
        "background": [
            {
                "properties": {
                    "show": literal("true"),
                    "color": {"solid": {"color": literal("'#FFFFFF'")}},
                    "transparency": literal("0L"),
                }
            }
        ],
        "border": [
            {
                "properties": {
                    "show": literal("true"),
                    "color": {"solid": {"color": literal("'#D7E3EC'")}},
                    "radius": literal("6D"),
                }
            }
        ],
    }


def slicer(name: str, field_name: str, title: str, x: int, y: int, width: int, tab: int) -> dict:
    field = column(field_name)
    return {
        "$schema": SCHEMA,
        "name": name,
        "position": position(x, y, width, 130, 10 + tab, tab),
        "visual": {
            "visualType": "slicer",
            "query": {
                "queryState": {
                    "Values": {
                        "projections": [
                            projection(field, f"{TABLE}.{field_name}", field_name, active=True)
                        ]
                    }
                }
            },
            "objects": {"data": [{"properties": {"mode": literal("'Dropdown'")}}]},
            "visualContainerObjects": container_title(title),
            "drillFilterOtherVisuals": True,
        },
        "filterConfig": {
            "filters": [{"name": f"filter_{name}", "field": field, "type": "Categorical"}]
        },
    }


def card(name: str, measure_name: str, title: str, x: int, y: int, width: int, tab: int) -> dict:
    field = measure(measure_name)
    return {
        "$schema": SCHEMA,
        "name": name,
        "position": position(x, y, width, 180, 10 + tab, tab),
        "visual": {
            "visualType": "cardVisual",
            "query": {
                "queryState": {
                    "Data": {
                        "projections": [
                            projection(field, f"{TABLE}.{measure_name}", measure_name)
                        ]
                    }
                }
            },
            "visualContainerObjects": container_title(title),
            "drillFilterOtherVisuals": True,
        },
        "filterConfig": {
            "filters": [{"name": f"filter_{name}", "field": field, "type": "Advanced"}]
        },
    }


def chart(
    name: str,
    visual_type: str,
    category_name: str,
    measure_name: str,
    title: str,
    x: int,
    y: int,
    width: int,
    height: int,
    tab: int,
    series_name: str | None = None,
) -> dict:
    category = column(category_name)
    metric = measure(measure_name)
    query_state = {
        "Category": {
            "projections": [
                projection(category, f"{TABLE}.{category_name}", category_name, active=True)
            ]
        },
        "Y": {
            "projections": [
                projection(metric, f"{TABLE}.{measure_name}", measure_name)
            ]
        },
    }
    filters = [
        {"name": f"category_{name}", "field": category, "type": "Categorical"},
        {"name": f"metric_{name}", "field": metric, "type": "Advanced"},
    ]
    if series_name:
        series = column(series_name)
        query_state["Series"] = {
            "projections": [
                projection(series, f"{TABLE}.{series_name}", series_name, active=True)
            ]
        }
        filters.append({"name": f"series_{name}", "field": series, "type": "Categorical"})
    return {
        "$schema": SCHEMA,
        "name": name,
        "position": position(x, y, width, height, 10 + tab, tab),
        "visual": {
            "visualType": visual_type,
            "query": {"queryState": query_state},
            "visualContainerObjects": container_title(title),
            "drillFilterOtherVisuals": True,
        },
        "filterConfig": {"filters": filters},
    }


def table(name: str, title: str, x: int, y: int, width: int, height: int, tab: int) -> dict:
    fields = ["CountryName", "IndicatorName", "Year", "Unit", "Value"]
    projections = [
        projection(column(field), f"{TABLE}.{field}", field)
        for field in fields
    ]
    return {
        "$schema": SCHEMA,
        "name": name,
        "position": position(x, y, width, height, 10 + tab, tab),
        "visual": {
            "visualType": "tableEx",
            "query": {"queryState": {"Values": {"projections": projections}}},
            "visualContainerObjects": container_title(title),
            "drillFilterOtherVisuals": True,
        },
        "filterConfig": {
            "filters": [
                {"name": f"field_{name}_{index}", "field": column(field), "type": "Advanced"}
                for index, field in enumerate(fields)
            ]
        },
    }


def page(name: str, display_name: str, visuals: list[dict]) -> tuple[dict, dict[str, dict]]:
    page_json = {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json",
        "name": name,
        "displayName": display_name,
        "displayOption": "FitToPage",
        "height": 1080,
        "width": 1920,
        "objects": {
            "background": [
                {
                    "properties": {
                        "color": {"solid": {"color": literal("'#F4F7FA'")}},
                        "transparency": literal("0L"),
                    }
                }
            ]
        },
    }
    return page_json, {visual["name"]: visual for visual in visuals}


def build_pages() -> dict[str, tuple[dict, dict[str, dict]]]:
    executive = [
        title_box("title_exec", "Global Digital Economy & Financial Inclusion"),
        title_box("subtitle_exec", "Executive overview | World Bank indicators, 2010–2024", y=82, size=13, subtitle=True),
        slicer("slicer_exec_indicator", "IndicatorName", "Indicator", 48, 145, 500, 1),
        slicer("slicer_exec_year", "Year", "Year", 568, 145, 300, 2),
        card("card_exec_latest", "Latest Observation Value", "Latest available value", 888, 145, 420, 3),
        card("card_exec_total", "Total Indicator Value", "Selected total", 1328, 145, 544, 4),
        chart(
            "chart_exec_country",
            "barChart",
            "CountryName",
            "Latest Observation Value",
            "Country comparison",
            48,
            310,
            1180,
            710,
            5,
        ),
        chart(
            "chart_exec_indicator",
            "columnChart",
            "IndicatorName",
            "Latest Observation Value",
            "Latest value by indicator",
            1248,
            310,
            624,
            710,
            6,
        ),
    ]
    trends = [
        title_box("title_trends", "Drivers & Trends"),
        title_box("subtitle_trends", "Compare long-run indicator movements by country", y=82, size=13, subtitle=True),
        slicer("slicer_trends_indicator", "IndicatorName", "Indicator", 48, 145, 620, 1),
        slicer("slicer_trends_country", "CountryName", "Country", 688, 145, 620, 2),
        card("card_trends_latest", "Latest Observation Value", "Latest available value", 1328, 145, 544, 3),
        chart(
            "chart_trends_line",
            "lineChart",
            "Year",
            "Total Indicator Value",
            "Indicator trend by country",
            48,
            310,
            1824,
            710,
            4,
            series_name="CountryName",
        ),
    ]
    quality = [
        title_box("title_quality", "Data Quality & Source Lineage"),
        title_box("subtitle_quality", "Inspect coverage, latest observations and source-ready records", y=82, size=13, subtitle=True),
        slicer("slicer_quality_country", "CountryName", "Country", 48, 145, 500, 1),
        slicer("slicer_quality_indicator", "IndicatorName", "Indicator", 568, 145, 740, 2),
        slicer("slicer_quality_year", "Year", "Year", 1328, 145, 544, 3),
        table("table_quality_records", "Validated indicator records", 48, 310, 1240, 710, 4),
        title_box(
            "quality_note",
            "Quality controls\n• Unique country–indicator–year keys\n• Referential integrity against country and indicator dimensions\n• Coverage restricted to 2010–2024\n• Source: World Bank Indicators API",
            y=360,
            size=15,
            subtitle=True,
        ),
    ]
    quality[-1]["position"] = position(1328, 310, 544, 420, 50, 5)
    return {
        "a1e7c0f10d1a4d2ab001": page("a1e7c0f10d1a4d2ab001", "Executive Overview", executive),
        "b2e7c0f10d1a4d2ab002": page("b2e7c0f10d1a4d2ab002", "Drivers & Trends", trends),
        "c3e7c0f10d1a4d2ab003": page("c3e7c0f10d1a4d2ab003", "Data Quality", quality),
    }


def write_json(archive: ZipFile, path: str, payload: dict) -> None:
    archive.writestr(path, json.dumps(payload, separators=(",", ":"), ensure_ascii=False))


def main() -> None:
    pages = build_pages()
    with ZipFile(SOURCE, "r") as source:
        existing = {
            info.filename: source.read(info.filename)
            for info in source.infolist()
            if not info.filename.startswith("Report/definition/pages/")
            and info.filename != "SecurityBindings"
        }

    with ZipFile(OUTPUT, "w", ZIP_DEFLATED) as target:
        for filename, content in existing.items():
            info = ZipInfo(filename)
            info.compress_type = ZIP_DEFLATED
            target.writestr(info, content)

        page_names = list(pages)
        write_json(
            target,
            "Report/definition/pages/pages.json",
            {
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
                "pageOrder": page_names,
                "activePageName": page_names[0],
            },
        )
        for page_name, (page_json, visuals) in pages.items():
            write_json(target, f"Report/definition/pages/{page_name}/page.json", page_json)
            for visual_name, visual_json in visuals.items():
                write_json(
                    target,
                    f"Report/definition/pages/{page_name}/visuals/{visual_name}/visual.json",
                    visual_json,
                )

    print(f"Built {OUTPUT}")
    print(f"Pages: {', '.join(page[0]['displayName'] for page in pages.values())}")


if __name__ == "__main__":
    main()
