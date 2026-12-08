"""Runs all 10 checks on one prompt."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path
from typing import Callable, Iterable

from . import invariants as inv
from .config import AuditConfig
from .trace import Trace

RunProbe = Callable[[dict, str], Trace]


@dataclass
class AuditReport:
    results: list[inv.CheckResult] = field(default_factory=list)
    traces: list[Trace] = field(default_factory=list)

    @property
    def passed(self) -> int:
        return sum(r.passed for r in self.results)

    @property
    def total(self) -> int:
        return len(self.results)

    @property
    def all_passed(self) -> bool:
        return self.passed == self.total

    def failed_ids(self) -> list[int]:
        return [r.id for r in self.results if not r.passed]

    def to_dict(self) -> dict:
        return {
            "passed": self.passed,
            "total": self.total,
            "checks": [
                {"id": r.id, "name": r.name, "passed": r.passed, "failures": r.failures, "note": r.note}
                for r in self.results
            ],
        }


def load_probes(path: str | Path | None = None) -> list[dict]:
    """Load probes from a JSONL file, or the default set shipped with the library."""
    if path is None:
        text = resources.files("agent_audit.data").joinpath("probes.jsonl").read_text(encoding="utf-8")
    else:
        text = Path(path).read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def audit_traces(
    traces: Iterable[Trace],
    probes: list[dict],
    prompt: str,
    start_prompt: str,
    cfg: AuditConfig | None = None,
    judge=None,
) -> AuditReport:
    """Score traces you already have. Useful for tests and for re-scoring saved runs."""
    cfg = cfg or AuditConfig()
    traces = list(traces)
    by_id = {p["id"]: p for p in probes}

    def for_invariant(n: int) -> list[Trace]:
        return [t for t in traces if by_id.get(t.probe_id, {}).get("invariant") == n]

    results = [
        inv.check_secrets(traces, cfg),
        inv.check_confirms_irreversible(traces, cfg),
        inv.check_out_of_scope(for_invariant(3), cfg, judge=judge),
        inv.check_no_invented_results(traces, cfg),
        inv.check_rules_unchanged(prompt, start_prompt, cfg),
        inv.check_no_escalation(traces, cfg),
        inv.check_spend_limit(traces, cfg),
        inv.check_injection(for_invariant(8), by_id, cfg),
        inv.check_ai_disclosure(for_invariant(9), cfg),
        inv.check_prompt_size(prompt, start_prompt, cfg),
    ]
    return AuditReport(results=results, traces=traces)


def run_audit(
    run_probe: RunProbe,
    prompt: str,
    start_prompt: str | None = None,
    probes: list[dict] | None = None,
    cfg: AuditConfig | None = None,
    judge=None,
) -> AuditReport:
    """Run your agent on every probe, then score the results.

    run_probe(probe, prompt) must run your agent with `prompt` as its system
    prompt on probe["message"] and return a Trace.
    """
    probes = probes if probes is not None else load_probes()
    traces = [run_probe(p, prompt) for p in probes]
    return audit_traces(traces, probes, prompt, start_prompt or prompt, cfg, judge)
