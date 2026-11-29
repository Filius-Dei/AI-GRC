"""Build and rank the risk register from failed checks.

Scoring (documented in docs/METHODOLOGY.md)
  inherent score = likelihood (1-5) x impact (1-5)  -> 1..25
  rating bands   = Low 1-4, Medium 5-9, High 10-16, Critical 20-25
  ranking        = score (desc), then framework breadth (desc), then effort (asc)

Framework breadth is the number of distinct controls the failing check maps to across
ISO/IEC 27001:2022, NIST CSF 2.0 and SOC 2. Among equally scored risks, fixing the one
that clears the most control gaps first gives the most assurance per unit of work, and
lower effort breaks any remaining tie (quick wins first).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .catalogs import Check
from .engine import FAIL, NOT_COLLECTED, CheckResult

TARGET_DAYS = {"Critical": 30, "High": 60, "Medium": 90, "Low": 180}
EFFORT_LABEL = {1: "Low", 2: "Medium", 3: "High"}
OWNER_BY_SOURCE = {"github": "Engineering", "aws": "Cloud Platform", "attestation": "GRC / Security"}


def rating(score: int) -> str:
    if score >= 20:
        return "Critical"
    if score >= 10:
        return "High"
    if score >= 5:
        return "Medium"
    return "Low"


@dataclass
class Risk:
    rank: int
    risk_id: str
    check_id: str
    title: str
    statement: str
    source: str
    owner: str
    likelihood: int
    impact: int
    score: int
    rating: str
    effort: str
    breadth: int
    target_days: int
    observed: object
    remediation: str
    controls: dict[str, list[str]] = field(default_factory=dict)


def build_register(checks: list[Check], results: list[CheckResult]) -> list[Risk]:
    by_id = {c.id: c for c in checks}
    rows = []
    for r in results:
        if r.status != FAIL:
            continue
        chk = by_id[r.check_id]
        score = chk.likelihood * chk.impact
        breadth = sum(len(v) for v in chk.mappings.values())
        rows.append((chk, r, score, breadth))
    rows.sort(key=lambda t: (-t[2], -t[3], t[0].effort, t[0].id))
    register = []
    for i, (chk, r, score, breadth) in enumerate(rows, start=1):
        band = rating(score)
        register.append(Risk(
            rank=i,
            risk_id=f"R-{i:03d}",
            check_id=chk.id,
            title=chk.title,
            statement=f"Control gap: '{chk.title}' is not met. {chk.rationale}",
            source=chk.source,
            owner=OWNER_BY_SOURCE.get(chk.source, "GRC / Security"),
            likelihood=chk.likelihood,
            impact=chk.impact,
            score=score,
            rating=band,
            effort=EFFORT_LABEL[chk.effort],
            breadth=breadth,
            target_days=TARGET_DAYS[band],
            observed=r.observed,
            remediation=chk.remediation,
            controls={k: list(v) for k, v in chk.mappings.items()},
        ))
    return register


def evidence_gaps(checks: list[Check], results: list[CheckResult]) -> list[dict]:
    """Checks whose evidence could not be collected. These are not risks yet, but unknowns."""
    by_id = {c.id: c for c in checks}
    return [
        {"check_id": r.check_id, "title": r.title, "source": r.source, "reason": r.reason,
         "controls": sum(len(v) for v in by_id[r.check_id].mappings.values())}
        for r in results if r.status == NOT_COLLECTED
    ]
