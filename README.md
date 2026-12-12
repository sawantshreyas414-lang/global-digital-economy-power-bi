# Global Digital Economy and Financial Inclusion Analytics

An end-to-end Power BI analyst portfolio project built from the official World Bank Indicators API. It compares eight economies from 2010-2024 and answers a practical question: **which markets offer the strongest combination of digital access, financial inclusion, infrastructure, economic capacity, and macro stability?**

Open `Global_Digital_Economy_Analytics_Advanced.pbix` in the free Power BI Desktop application. The finished report contains three interactive pages and does not require a paid Power BI workspace.

## Business deliverable

The report is designed as a three-page executive product:

1. **Executive Overview** — digital-opportunity score, rank, maturity band, latest year, and country comparison.
2. **Drivers and Trends** — indicator trends, YoY change, five-year CAGR, and component-level drill-down.
3. **Data Quality** — coverage, latest available year, missing observations, and source lineage.

The repository includes dimensional source tables for a star-schema implementation:

`DimCountry (1) -> FactIndicator (*) <- (1) DimIndicator`

`DimDate (1) -> FactIndicator (*)`

The ready-to-open PBIX uses the consolidated `digital_economy_analytics.csv` table for portability. The dimensional CSVs and governed DAX source in `model/` demonstrate how the report can be migrated to the star schema above.

## Advanced Power BI features

- DAX filter context with `CALCULATE`, `REMOVEFILTERS`, `ALLSELECTED`, and iterators.
- Time-aware latest-value, prior-year, YoY, and five-year CAGR measures.
- Dynamic country ranking with `RANKX`.
- A weighted, normalised digital-opportunity score and market-maturity segmentation.
- DAX Query View validation queries for regression testing and exception reporting.
- Dedicated date dimension and explicit star-schema relationships.
- Data-quality tests and an Azure Pipelines CI definition.

## Refresh and validation

```powershell
python scripts/download_world_bank.py
python tests/validate_data.py
```

The checked-in PBIX already contains the report and embedded data model. For model-development practice, import the four dimensional CSV files from `data/`, rename the fact table to `FactIndicator`, create the one-to-many relationships, and add the governed measures from `model/measures.dax`.

## Azure DevOps story

`azure-pipelines.yml` runs on every pull request and main-branch change. It validates referential integrity and coverage, checks that the PBIX and governed DAX sources exist, and publishes the complete project as a versioned pipeline artifact. A production deployment can be added with a service principal and the Power BI/Fabric REST APIs; credentials must be held in an Azure DevOps variable group, never committed.

The supplied `azure_devops_work_items.csv` can be used as a starter backlog. It separates ingestion, semantic modelling, report UX, validation, and deployment into demonstrable analyst/BI-engineering work items.

## Source

World Bank Indicators API v2. The retrieval script retains raw API responses and produces a reproducible manifest. Values may be revised by the source agency; the dashboard should display the retrieval date and latest available year. CBDC or digital-payments readiness can be discussed as one optional use case, rather than the report's sole purpose.

