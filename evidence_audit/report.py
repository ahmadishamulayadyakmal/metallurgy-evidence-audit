"""Deterministic JSON and CSV scorecard writers."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

from . import __version__
from .model import LABELS, CaseScore

CSV_FIELDS = ("repo", "check", "status", "detail")


def build_summary(scores: Sequence[CaseScore], *, network: bool, cases_root: str) -> dict[str, Any]:
    """Aggregate per-repo tallies into a single summary block."""
    checks = {label: 0 for label in LABELS}
    claims = {label: 0 for label in ("REPRODUCED", "EXTERNAL", "UNVERIFIED")}
    for score in scores:
        for label, count in score.tally().items():
            checks[label] += count
        for label, count in score.claim_tally().items():
            claims[label] += count
    total = sum(checks.values())
    return {
        "cases_root": cases_root,
        "repos_scanned": len(scores),
        "network_enabled": network,
        "checks_total": total,
        "checks": checks,
        "check_pass_pct": round(100.0 * checks["PASS"] / total, 1) if total else 0.0,
        "claims_total": sum(claims.values()),
        "claims": claims,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "auditor_version": __version__,
    }


def build_document(scores: Sequence[CaseScore], *, network: bool, cases_root: str) -> dict[str, Any]:
    return {
        "summary": build_summary(scores, network=network, cases_root=cases_root),
        "cases": [score.to_dict() for score in scores],
    }


def write_json(document: dict[str, Any], path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(document, indent=2, ensure_ascii=False, sort_keys=False) + "\n",
        encoding="utf-8",
    )


def write_csv(scores: Sequence[CaseScore], path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for score in scores:
            for check in score.checks:
                writer.writerow(check.to_dict())


def format_console(scores: Sequence[CaseScore], summary: dict[str, Any]) -> str:
    lines = []
    for score in scores:
        tally = score.tally()
        lines.append(
            f"{score.repo}: PASS={tally['PASS']} FAIL={tally['FAIL']} "
            f"UNVERIFIED={tally['UNVERIFIED']}"
        )
    lines.append(
        "TOTAL: "
        + " ".join(f"{label}={summary['checks'][label]}" for label in LABELS)
        + f" (of {summary['checks_total']} checks)"
    )
    return "\n".join(lines)
