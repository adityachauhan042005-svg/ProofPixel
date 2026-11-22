"""Common result format used by EVERY analysis module.

Rule: every module returns make_result(...). The UI and the PDF report
only depend on this shape, so A and B can work in parallel.
"""
from typing import Any

VALID_STATUS = {"ok", "inconclusive", "unavailable", "error"}


def make_result(module: str, status: str, summary: str,
                details: dict[str, Any] | None = None,
                limitation: str = "") -> dict[str, Any]:
    if status not in VALID_STATUS:
        raise ValueError(f"status must be one of {VALID_STATUS}")
    return {
        "module": module,
        "status": status,
        "summary": summary,
        "details": details or {},
        "limitation": limitation,
    }
