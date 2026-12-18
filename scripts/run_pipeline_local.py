"""Local runner for the Industrial Robotics KPI QA & Multi-Sheet Excel pipeline.

Executes the repository SQL schema and synthetic seed data against an in-memory
SQLite engine (mirroring the MySQL 8.0 view) so engineers and CI can validate
the exact exception-based QA rules and inspect the generated .xlsx workbook
without requiring a running MySQL container.
"""

from __future__ import annotations

import re
import sqlite3
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_SQL = ROOT / "sql" / "schema.sql"
SEED_SQL = ROOT / "sql" / "seed_data.sql"
DEFAULT_OUTPUT = ROOT / "output" / "robotics_kpi_report.xlsx"

YOY_THRESHOLD = 0.35


@dataclass(frozen=True)
class QAException:
    segment: str
    region: str
    report_year: int
    rule: str
    detail: str


def _mysql_to_sqlite(sql_text: str) -> str:
    """Adapt MySQL 8.0 DDL constructs for local SQLite verification."""
    text = re.sub(r"\bINT\s+PRIMARY\s+KEY\s+AUTO_INCREMENT\b", "INTEGER PRIMARY KEY AUTOINCREMENT", sql_text, flags=re.I)
    text = re.sub(r"\)\s*ENGINE=InnoDB[^;]*;", ");", text, flags=re.I)
    text = re.sub(r"\bCREATE\s+OR\s+REPLACE\s+VIEW\b", "CREATE VIEW IF NOT EXISTS", text, flags=re.I)
    return text


def load_rows_from_sql(category: str = "Industrial Robotics") -> list[dict[str, Any]]:
    """Load synthetic robotics KPI rows using the repository's SQL schema and view."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    try:
        conn.executescript(_mysql_to_sqlite(SCHEMA_SQL.read_text(encoding="utf-8")))
        conn.executescript(SEED_SQL.read_text(encoding="utf-8"))
        cursor = conn.execute(
            """
            SELECT category, segment_name, display_label, region, report_year,
                   installed_units, uptime_pct, cycle_efficiency_pct, avg_maintenance_usd
            FROM vw_robotics_kpi_extract
            WHERE category = ?
            ORDER BY segment_name, region, report_year
            """,
            (category,),
        )
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def run_qa_checks(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Apply exception-based QA rules mirroring nodered/flows.json."""
    by_segment: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_segment[row["segment_name"]].append(row)

    exceptions: list[QAException] = []
    overview: list[dict[str, Any]] = []

    for segment, items in by_segment.items():
        items.sort(key=lambda r: (r["region"], r["report_year"]))
        seg_exceptions = 0
        prev_by_region: dict[str, dict[str, Any]] = {}

        for row in items:
            region = row["region"]
            year = int(row["report_year"])
            units = row["installed_units"]
            uptime = row["uptime_pct"]
            efficiency = row["cycle_efficiency_pct"]

            if units is None or uptime is None or efficiency is None:
                exceptions.append(
                    QAException(segment, region, year, "NULL_METRIC", "Required KPI value is NULL")
                )
                seg_exceptions += 1

            if uptime is not None and (float(uptime) < 0.0 or float(uptime) > 100.0):
                exceptions.append(
                    QAException(
                        segment,
                        region,
                        year,
                        "INVALID_BOUNDS",
                        f"uptime_pct={uptime} outside valid [0, 100] range",
                    )
                )
                seg_exceptions += 1

            prev = prev_by_region.get(region)
            if prev is not None:
                prev_year = int(prev["report_year"])
                if year - prev_year > 1:
                    for missing_year in range(prev_year + 1, year):
                        exceptions.append(
                            QAException(
                                segment,
                                region,
                                missing_year,
                                "MISSING_YEAR",
                                f"Gap detected between {prev_year} and {year}",
                            )
                        )
                        seg_exceptions += 1

                if prev["installed_units"] and units:
                    yoy = (float(units) - float(prev["installed_units"])) / float(prev["installed_units"])
                    if abs(yoy) > YOY_THRESHOLD:
                        exceptions.append(
                            QAException(
                                segment,
                                region,
                                year,
                                "YOY_OUTLIER",
                                f"YoY installed_units change {yoy * 100:+.1f}% exceeds +/-35% threshold",
                            )
                        )
                        seg_exceptions += 1

            prev_by_region[region] = row

        overview.append(
            {
                "segment": segment,
                "display_label": items[0]["display_label"],
                "rows_extracted": len(items),
                "exceptions_found": seg_exceptions,
                "publish_status": "READY_TO_PUBLISH" if seg_exceptions == 0 else "NEEDS_REVIEW",
            }
        )

    return {
        "generated_on": date.today().isoformat(),
        "rows_extracted": len(rows),
        "exceptions_found": len(exceptions),
        "publish_status": "READY_TO_PUBLISH" if not exceptions else "NEEDS_REVIEW",
        "overview": overview,
        "exceptions": exceptions,
        "segments": dict(by_segment),
    }


def _style_header(ws: Any, col_count: int) -> None:
    header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    for col in range(1, col_count + 1):
        cell = ws.cell(row=1, column=col)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.freeze_panes = "A2"


def _autofit(ws: Any) -> None:
    for col_idx, col_cells in enumerate(ws.columns, start=1):
        max_len = max((len(str(c.value)) if c.value is not None else 0) for c in col_cells)
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max_len + 4, 48)


def export_excel(result: dict[str, Any], output_path: Path = DEFAULT_OUTPUT) -> Path:
    """Write a platform-ready multi-sheet Excel workbook with Overview, segments, and QA_Exceptions."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()

    green_fill = PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid")
    amber_fill = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")
    red_fill = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")

    # Sheet 1: Overview
    ws_overview = wb.active
    ws_overview.title = "Overview"
    overview_headers = ["Segment", "Display Label", "Rows Extracted", "Exceptions Found", "Publish Status"]
    ws_overview.append(overview_headers)
    _style_header(ws_overview, len(overview_headers))

    for row_idx, item in enumerate(result["overview"], start=2):
        ws_overview.append(
            [
                item["segment"],
                item["display_label"],
                item["rows_extracted"],
                item["exceptions_found"],
                item["publish_status"],
            ]
        )
        status_cell = ws_overview.cell(row=row_idx, column=5)
        status_cell.fill = green_fill if item["publish_status"] == "READY_TO_PUBLISH" else amber_fill
        status_cell.font = Font(bold=True)
    _autofit(ws_overview)

    # Segment sheets
    seg_headers = [
        "Region",
        "Report Year",
        "Installed Units",
        "Uptime (%)",
        "Cycle Efficiency (%)",
        "Avg Maintenance (USD)",
    ]
    for segment_name, items in result["segments"].items():
        ws_seg = wb.create_sheet(title=segment_name[:31])
        ws_seg.append(seg_headers)
        _style_header(ws_seg, len(seg_headers))
        for r in items:
            ws_seg.append(
                [
                    r["region"],
                    r["report_year"],
                    r["installed_units"],
                    r["uptime_pct"],
                    r["cycle_efficiency_pct"],
                    r["avg_maintenance_usd"],
                ]
            )
        _autofit(ws_seg)

    # QA Exceptions sheet
    ws_qa = wb.create_sheet(title="QA_Exceptions")
    qa_headers = ["Segment", "Region", "Report Year", "Rule", "Detail"]
    ws_qa.append(qa_headers)
    _style_header(ws_qa, len(qa_headers))
    for row_idx, exc in enumerate(result["exceptions"], start=2):
        ws_qa.append([exc.segment, exc.region, exc.report_year, exc.rule, exc.detail])
        ws_qa.cell(row=row_idx, column=4).fill = red_fill
        ws_qa.cell(row=row_idx, column=4).font = Font(bold=True)
    _autofit(ws_qa)

    wb.save(output_path)
    return output_path


def main() -> None:
    rows = load_rows_from_sql()
    result = run_qa_checks(rows)
    out = export_excel(result)
    print(f"Workbook generated: {out}")
    print(f"Rows extracted: {result['rows_extracted']} | Exceptions found: {result['exceptions_found']} | Status: {result['publish_status']}")
    for item in result["overview"]:
        print(f"  - {item['segment']}: {item['rows_extracted']} rows, {item['exceptions_found']} exceptions -> {item['publish_status']}")
    for exc in result["exceptions"]:
        print(f"  [QA] {exc.segment} ({exc.report_year}) {exc.rule}: {exc.detail}")


if __name__ == "__main__":
    main()
