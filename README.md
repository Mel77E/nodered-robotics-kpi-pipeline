# Node-RED Robotics KPI Automation Pipeline

Automated **MySQL -> Node-RED -> Exception-Based QA -> Multi-Sheet Excel** reporting pipeline designed for industrial robotics KPI curation (`Cobots`, `AMRs`, `Articulated_Arms`).

Instead of forcing analysts to manually query databases and inspect every time-series row before a platform update, this pipeline extracts target segments automatically, runs deterministic data-quality gates, flags only anomalies for human review, logs every run to an audit table, and outputs a publication-ready `.xlsx` workbook.

## Architecture

```mermaid
flowchart LR
    A[Cron / Manual Trigger<br/>Node-RED Inject] --> B[Parameterized SQL Builder<br/>Category Filter]
    B --> C[(MySQL 8.0<br/>vw_robotics_kpi_extract)]
    C --> D[Exception-Based QA Gate<br/>NULL / Bounds / Gaps / YoY]
    D --> E[Multi-Sheet Excel Export<br/>Overview + Segments + QA_Exceptions]
    D --> F[(MySQL Audit Log<br/>pipeline_audit_log)]
    D -. Pipeline Error .-> G[Catch Node & Structured Alert]
```

## Engineering & Security Highlights

* **Deterministic Before AI:** Applies transparent, auditable SQL and rule-based anomaly detection (`NULL_METRIC`, `INVALID_BOUNDS`, `MISSING_YEAR`, `YOY_OUTLIER > +/-35%`)—avoiding unnecessary LLM cost or non-determinism where strict validation is required.
* **Exception-Based Review Workflow:** Clean segments (e.g., `Cobots`) are tagged `READY_TO_PUBLISH` in green, while segments containing anomalies (`AMRs`, `Articulated_Arms`) are tagged `NEEDS_REVIEW` and isolated into a dedicated `QA_Exceptions` sheet.
* **Secure by Design:** Uses parameterized SQL queries (`?`), environment-variable database configuration (`${MYSQL_HOST}`, `${MYSQL_DATABASE}`), `.env` secret isolation, and structured error handling (`catch` node).
* **Full Auditability:** Every scheduled or manual execution records trigger source, row count, exception count, publish status, and output filename in `pipeline_audit_log`.

## Repository Structure

```text
nodered-robotics-kpi-pipeline/
├── .github/workflows/ci.yml      # Automated pytest + workbook verification
├── nodered/
│   ├── flows.json                # Importable Node-RED flow (MySQL + QA + Audit + Catch)
│   └── package.json              # Node-RED MySQL dependency manifest
├── scripts/
│   └── run_pipeline_local.py     # Zero-container local runner & .xlsx generator
├── sql/
│   ├── schema.sql                # MySQL 8.0 tables, analytical view & audit log
│   └── seed_data.sql             # Synthetic DACH robotics KPI data with deliberate anomalies
├── tests/
│   └── test_pipeline.py          # Flow schema, security, QA rule & Excel output tests
├── .env.example                  # Safe environment variable template
├── docker-compose.yml            # One-command MySQL 8.0 + Node-RED stack
└── requirements.txt              # Python dependencies for local runner & CI
```

## Quick Start

### Option 1: Local Verification & Excel Export (No Docker Required)

```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS / Linux:      source .venv/bin/activate

pip install -r requirements.txt
python scripts/run_pipeline_local.py
pytest -v
```

Generated workbook (`output/robotics_kpi_report.xlsx`) contains:
* `Overview`: Segment-level row counts, exception totals, and color-coded status (`READY_TO_PUBLISH` / `NEEDS_REVIEW`)
* `AMRs`, `Articulated_Arms`, `Cobots`: Standardized time-series sheets ready for downstream upload
* `QA_Exceptions`: Actionable anomaly log listing segment, region, year, rule, and detail

### Option 2: Full MySQL + Node-RED Stack (Docker Compose)

```bash
cp .env.example .env
# Update credentials in .env before starting
docker compose up -d
```

Open Node-RED at `http://localhost:1880` and trigger **Manual Trigger: Robotics** (or wait for the Monday `08:00` schedule).

---
*Disclaimer: All robotics KPI datasets, production logs, Node-RED flows, and quality reporting templates in this repository are fully synthetic and developed independently for demonstration purposes.*

*Copyright (c) 2026 Melda Elmas. All rights reserved. Published for technical evaluation and portfolio review.*
