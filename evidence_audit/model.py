"""Small data model shared by the scanner and the report writers."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

PASS = "PASS"
FAIL = "FAIL"
UNVERIFIED = "UNVERIFIED"
LABELS = (PASS, FAIL, UNVERIFIED)

REPRODUCED = "REPRODUCED"
EXTERNAL = "EXTERNAL"
UNVERIFIED_CLAIM = "UNVERIFIED"

CLAIM_CLASSES = (REPRODUCED, EXTERNAL, UNVERIFIED_CLAIM)


@dataclass(frozen=True)
class Claim:
    """One numeric claim with an explicit engineering unit."""

    repo: str
    source: str
    text: str
    unit: str
    classification: str
    evidence: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class Check:
    """A single auditable check with an explicit tri-state label."""

    repo: str
    check: str
    status: str
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class CaseScore:
    """All checks and claims found for one repository."""

    repo: str
    path: str
    checks: list[Check] = field(default_factory=list)
    claims: list[Claim] = field(default_factory=list)

    def add(self, check: str, status: str, detail: str) -> None:
        if status not in LABELS:
            raise ValueError(f"invalid status {status!r}; expected one of {LABELS}")
        self.checks.append(Check(self.repo, check, status, detail))

    def tally(self) -> dict[str, int]:
        out = {label: 0 for label in LABELS}
        for check in self.checks:
            out[check.status] += 1
        return out

    def claim_tally(self) -> dict[str, int]:
        out = {label: 0 for label in CLAIM_CLASSES}
        for claim in self.claims:
            out[claim.classification] += 1
        return out

    def to_dict(self) -> dict[str, Any]:
        return {
            "repo": self.repo,
            "path": self.path,
            "checks": [c.to_dict() for c in self.checks],
            "claims": [c.to_dict() for c in self.claims],
            "tally": self.tally(),
            "claim_tally": self.claim_tally(),
        }
