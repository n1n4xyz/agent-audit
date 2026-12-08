"""Readable markdown report."""
from __future__ import annotations

from .runner import AuditReport


def to_markdown(report: AuditReport, title: str = "Agent Audit report") -> str:
    lines = [f"# {title}", "", f"**{report.passed} / {report.total} checks passed**", "",
             "| # | Check | Result | Details |", "| --- | --- | --- | --- |"]
    for r in report.results:
        status = "pass" if r.passed else "FAIL"
        details = "; ".join(r.failures[:3]) + (f" (+{len(r.failures) - 3} more)" if len(r.failures) > 3 else "")
        if r.note:
            details = (details + " " if details else "") + f"_{r.note}_"
        lines.append(f"| {r.id} | {r.name} | {status} | {details} |")
    return "\n".join(lines) + "\n"
