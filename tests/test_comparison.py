from __future__ import annotations

import json
from pathlib import Path

import pytest

from decklint.comparison import ComparisonError, load_audit_report

from .report_factory import make_report


def test_load_audit_report_rejects_wrong_schema(tmp_path: Path) -> None:
    path = tmp_path / "report.json"
    report = make_report()
    report["schemaVersion"] = "unknown/v9"
    path.write_text(json.dumps(report), encoding="utf-8")

    with pytest.raises(ComparisonError, match="decklint-report/v1"):
        load_audit_report(path)


def test_load_audit_report_rejects_non_object_root(tmp_path: Path) -> None:
    path = tmp_path / "report.json"
    path.write_text("[]", encoding="utf-8")

    with pytest.raises(ComparisonError, match="JSON object"):
        load_audit_report(path)
