"""Download and shape official World Bank data for the Power BI model."""

from __future__ import annotations

import csv
import json
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"

COUNTRIES = {
    "GBR": ("United Kingdom", "Europe"),
    "USA": ("United States", "North America"),
    "DEU": ("Germany", "Europe"),
    "SWE": ("Sweden", "Europe"),
    "IND": ("India", "Asia"),
    "CHN": ("China", "Asia"),
    "NGA": ("Nigeria", "Africa"),
    "BRA": ("Brazil", "South America"),
}

INDICATORS = {
    "IT.NET.USER.ZS": ("Individuals using the Internet", "% of population", "Digital access", 0.25),
    "IT.NET.SECR.P6": ("Secure Internet servers", "per 1 million people", "Digital infrastructure", 0.20),
    "EG.ELC.ACCS.ZS": ("Access to electricity", "% of population", "Infrastructure", 0.15),
    "FB.CBK.BRCH.P5": ("Commercial bank branches", "per 100,000 adults", "Financial access", 0.10),
    "FX.OWN.TOTL.ZS": ("Account ownership", "% age 15+", "Financial inclusion", 0.20),
    "FP.CPI.TOTL.ZG": ("Inflation, consumer prices", "annual %", "Macro stability", 0.10),
    "NY.GDP.PCAP.CD": ("GDP per capita", "current US$", "Economic capacity", 0.00),
}


def fetch_indicator(code: str) -> list[dict]:
    countries = ";".join(COUNTRIES)
    query = urllib.parse.urlencode({"format": "json", "per_page": 20000, "date": "2010:2024"})
    url = f"https://api.worldbank.org/v2/country/{countries}/indicator/{code}?{query}"
    with urllib.request.urlopen(url, timeout=60) as response:
        payload = json.load(response)
    if not isinstance(payload, list) or len(payload) < 2:
        raise RuntimeError(f"Unexpected response for {code}: {payload!r}")
    return payload[1] or []


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    facts: list[dict] = []
    metadata: list[dict] = []

    for code, (name, unit, category, weight) in INDICATORS.items():
        rows = fetch_indicator(code)
        (RAW / f"{code}.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
        metadata.append({
            "IndicatorCode": code,
            "IndicatorName": name,
            "Unit": unit,
            "Category": category,
            "ReadinessWeight": weight,
        })
        for row in rows:
            value = row.get("value")
            country_code = row.get("countryiso3code")
            if value is None or country_code not in COUNTRIES:
                continue
            year = int(row["date"])
            facts.append({
                "CountryCode": country_code,
                "IndicatorCode": code,
                "Year": year,
                "YearDate": f"{year}-01-01",
                "Value": round(float(value), 6),
            })

    facts.sort(key=lambda r: (r["CountryCode"], r["IndicatorCode"], r["Year"]))
    countries = [
        {"CountryCode": code, "CountryName": name, "Region": region}
        for code, (name, region) in COUNTRIES.items()
    ]
    dates = [
        {
            "YearDate": f"{year}-01-01",
            "Year": year,
            "Decade": f"{year // 10 * 10}s",
            "IsLatestCompleteYear": year == 2023,
        }
        for year in range(2010, 2025)
    ]

    write_csv(PROCESSED / "fact_country_indicator.csv",
              ["CountryCode", "IndicatorCode", "Year", "YearDate", "Value"], facts)
    write_csv(PROCESSED / "dim_country.csv",
              ["CountryCode", "CountryName", "Region"], countries)
    write_csv(PROCESSED / "dim_indicator.csv",
              ["IndicatorCode", "IndicatorName", "Unit", "Category", "ReadinessWeight"], metadata)
    write_csv(PROCESSED / "dim_date.csv",
              ["YearDate", "Year", "Decade", "IsLatestCompleteYear"], dates)
    country_lookup = {r["CountryCode"]: r for r in countries}
    indicator_lookup = {r["IndicatorCode"]: r for r in metadata}
    analytics_rows = []
    for fact in facts:
        analytics_rows.append({
            **fact,
            "CountryName": country_lookup[fact["CountryCode"]]["CountryName"],
            "Region": country_lookup[fact["CountryCode"]]["Region"],
            "IndicatorName": indicator_lookup[fact["IndicatorCode"]]["IndicatorName"],
            "Unit": indicator_lookup[fact["IndicatorCode"]]["Unit"],
            "Category": indicator_lookup[fact["IndicatorCode"]]["Category"],
            "ReadinessWeight": indicator_lookup[fact["IndicatorCode"]]["ReadinessWeight"],
        })
    write_csv(
        PROCESSED / "digital_economy_analytics.csv",
        ["CountryCode", "CountryName", "Region", "IndicatorCode", "IndicatorName", "Unit",
         "Category", "ReadinessWeight", "Year", "YearDate", "Value"],
        analytics_rows,
    )
    manifest = {
        "source": "World Bank Indicators API v2",
        "retrieved_utc": date.today().isoformat(),
        "countries": len(COUNTRIES),
        "indicators": len(INDICATORS),
        "fact_rows": len(facts),
        "year_range": [2010, 2024],
    }
    (DATA / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
