from __future__ import annotations

import json
from pathlib import Path


MAX_REPORT_BYTES = 100 * 1024 * 1024


class ComparisonError(ValueError):
    """Raised when audit reports cannot be compared safely."""


def load_audit_report(path: Path) -> dict[str, object]:
    path = Path(path)
    if not path.is_file():
        raise ComparisonError(f"Audit report not found: {path.name}")
    if path.stat().st_size > MAX_REPORT_BYTES:
        raise ComparisonError("Audit report exceeds the 100 MiB safety limit")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ComparisonError(f"Invalid audit report JSON: {path.name}") from exc
    if not isinstance(payload, dict):
        raise ComparisonError("Audit report root must be a JSON object")
    if payload.get("schemaVersion") != "decklint-report/v1":
        raise ComparisonError("Audit report must use decklint-report/v1")
    for key in (
        "file",
        "scores",
        "summary",
        "findings",
        "slides",
        "profile",
        "renderer",
    ):
        if key not in payload:
            raise ComparisonError(f"Audit report is missing required field: {key}")
    return payload
