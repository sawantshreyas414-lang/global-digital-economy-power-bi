"""Dependency-free checks suitable for local runs and Azure Pipelines."""

from __future__ import annotations

import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def rows(name: str) -> list[dict[str, str]]:
    with (DATA / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> None:
    facts = rows("fact_country_indicator.csv")
    countries = rows("dim_country.csv")
    indicators = rows("dim_indicator.csv")
    dates = rows("dim_date.csv")
    assert len(countries) == 8, "Expected eight comparison countries"
    assert len(indicators) == 7, "Expected seven indicators"
    assert len(dates) == 15, "Expected a complete 2010-2024 date dimension"
    assert len(facts) > 500, "Fact table is unexpectedly small"
    country_keys = {r["CountryCode"] for r in countries}
    indicator_keys = {r["IndicatorCode"] for r in indicators}
    assert {r["CountryCode"] for r in facts} <= country_keys
    assert {r["IndicatorCode"] for r in facts} <= indicator_keys
    assert all(2010 <= int(r["Year"]) <= 2024 for r in facts)
    assert len({(r["CountryCode"], r["IndicatorCode"], r["Year"]) for r in facts}) == len(facts)
    print(f"Validated {len(facts)} fact rows, {len(countries)} countries, {len(indicators)} indicators")


if __name__ == "__main__":
    main()
