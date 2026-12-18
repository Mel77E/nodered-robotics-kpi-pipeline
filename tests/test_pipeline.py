from __future__ import annotations

import json
import sys
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.run_pipeline_local import export_excel, load_rows_from_sql, run_qa_checks


def test_nodered_flow_structure_and_security() -> None:
    flow_path = ROOT / "nodered" / "flows.json"
    nodes = json.loads(flow_path.read_text(encoding="utf-8"))
    assert isinstance(nodes, list) and len(nodes) >= 10

    node_types = {node["type"] for node in nodes}
    assert {"tab", "MySQLdatabase", "inject", "function", "mysql", "file", "catch"}.issubset(node_types)

    mysql_cfg = next(node for node in nodes if node["type"] == "MySQLdatabase")
    assert mysql_cfg["host"] == "${MYSQL_HOST}"
    assert mysql_cfg["db"] == "${MYSQL_DATABASE}"

    query_node = next(node for node in nodes if node["id"] == "fn-build-query")
    assert "WHERE category = ?" in query_node["func"]

    audit_node = next(node for node in nodes if node["id"] == "fn-audit-insert")
    assert "INSERT INTO pipeline_audit_log" in audit_node["func"]
    assert "VALUES (?, ?, ?, ?, ?, ?)" in audit_node["func"]


def test_sql_load_and_exception_based_qa() -> None:
    rows = load_rows_from_sql("Industrial Robotics")
    assert len(rows) == 17

    result = run_qa_checks(rows)
    assert result["rows_extracted"] == 17
    assert result["exceptions_found"] == 4
    assert result["publish_status"] == "NEEDS_REVIEW"

    status_by_segment = {item["segment"]: item["publish_status"] for item in result["overview"]}
    assert status_by_segment == {
        "AMRs": "NEEDS_REVIEW",
        "Articulated_Arms": "NEEDS_REVIEW",
        "Cobots": "READY_TO_PUBLISH",
    }

    found_rules = {(exc.segment, exc.report_year, exc.rule) for exc in result["exceptions"]}
    assert found_rules == {
        ("AMRs", 2024, "NULL_METRIC"),
        ("AMRs", 2026, "YOY_OUTLIER"),
        ("Articulated_Arms", 2023, "MISSING_YEAR"),
        ("Articulated_Arms", 2025, "INVALID_BOUNDS"),
    }


def test_excel_export_generates_expected_sheets(tmp_path: Path) -> None:
    rows = load_rows_from_sql("Industrial Robotics")
    result = run_qa_checks(rows)
    output_file = tmp_path / "test_robotics_kpi_report.xlsx"

    export_excel(result, output_file)
    assert output_file.exists()

    wb = load_workbook(output_file)
    assert wb.sheetnames == ["Overview", "AMRs", "Articulated_Arms", "Cobots", "QA_Exceptions"]
    assert wb["Overview"].max_row == 4
    assert wb["Cobots"].max_row == 7
    assert wb["QA_Exceptions"].max_row == 5
