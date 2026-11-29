"""Evaluate evidence snapshots against the check library and roll results up to framework controls.

Status vocabulary
  check:   pass | fail | not_collected
  control: compliant | partial | non_compliant | not_assessed

A control is "not_assessed" when no automated or attested evidence is mapped to it
(or none of the mapped evidence was collected). Such controls still need manual
evidence before an audit; they are never counted as compliant.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from typing import Any

from .catalogs import Check, Framework

PASS, FAIL, NOT_COLLECTED = "pass", "fail", "not_collected"
COMPLIANT, PARTIAL, NON_COMPLIANT, NOT_ASSESSED = "compliant", "partial", "non_compliant", "not_assessed"


@dataclass
class CheckResult:
    check_id: str
    title: str
    source: str
    status: str
    observed: Any
    expected: Any
    reason: str = ""


@dataclass
class ControlResult:
    framework: str
    control_id: str
    title: str
    group: str
    kind: str
    status: str
    checks: list[str] = field(default_factory=list)
    failing_checks: list[str] = field(default_factory=list)


def _parse_date(value: Any) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str) and value:
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
        except ValueError:
            return None
    return None


def snapshot_date(snapshot: dict) -> date:
    d = _parse_date(snapshot.get("collected_at"))
    return d or date.today()


def evaluate_check(check: Check, evidence: dict[str, Any], as_of: date) -> CheckResult:
    """Apply one check to an evidence dictionary."""
    base = dict(check_id=check.id, title=check.title, source=check.source, expected=check.expected)
    if check.evidence not in evidence or evidence[check.evidence] is None:
        return CheckResult(status=NOT_COLLECTED, observed=None, reason="evidence not collected", **base)
    value = evidence[check.evidence]
    op = check.operator
    try:
        if op == "is_true":
            ok = value is True
        elif op == "is_false":
            ok = value is False
        elif op == "eq":
            ok = value == check.expected
        elif op == "gte":
            ok = float(value) >= float(check.expected)
        elif op == "lte":
            ok = float(value) <= float(check.expected)
        elif op == "age_days_lte":
            d = _parse_date(value)
            if d is None:
                return CheckResult(status=FAIL, observed=value, reason="date missing or invalid", **base)
            age = (as_of - d).days
            ok = 0 <= age <= int(check.expected)
            return CheckResult(status=PASS if ok else FAIL, observed=value,
                               reason=f"{age} days old (limit {check.expected})", **base)
        else:  # pragma: no cover - guarded by validate_library
            raise ValueError(op)
    except (TypeError, ValueError):
        return CheckResult(status=FAIL, observed=value, reason="evidence has an unexpected type", **base)
    return CheckResult(status=PASS if ok else FAIL, observed=value, **base)


def evaluate_snapshot(checks: list[Check], snapshot: dict) -> list[CheckResult]:
    as_of = snapshot_date(snapshot)
    evidence = snapshot.get("evidence", {})
    return [evaluate_check(c, evidence, as_of) for c in checks]


def control_status(results: list[CheckResult]) -> str:
    evaluated = [r for r in results if r.status != NOT_COLLECTED]
    if not evaluated:
        return NOT_ASSESSED
    passed = sum(r.status == PASS for r in evaluated)
    if passed == len(evaluated):
        return COMPLIANT
    if passed == 0:
        return NON_COMPLIANT
    return PARTIAL


def rollup(framework: Framework, checks: list[Check], results: list[CheckResult]) -> list[ControlResult]:
    by_check = {r.check_id: r for r in results}
    mapped: dict[str, list[str]] = {}
    for chk in checks:
        for cid in chk.mappings.get(framework.id, ()):
            mapped.setdefault(cid, []).append(chk.id)
    out = []
    for ctrl in framework.controls:
        ids = mapped.get(ctrl.id, [])
        rs = [by_check[i] for i in ids if i in by_check]
        out.append(ControlResult(
            framework=framework.id, control_id=ctrl.id, title=ctrl.title, group=ctrl.group,
            kind=ctrl.kind, status=control_status(rs), checks=ids,
            failing_checks=[r.check_id for r in rs if r.status == FAIL],
        ))
    return out


def summarize(controls: list[ControlResult], kind: str = "control") -> dict[str, Any]:
    """Headline numbers. Score counts partial as half; coverage is assessed / total."""
    rows = [c for c in controls if c.kind == kind]
    counts = {s: sum(c.status == s for c in rows) for s in (COMPLIANT, PARTIAL, NON_COMPLIANT, NOT_ASSESSED)}
    total = len(rows)
    assessed = total - counts[NOT_ASSESSED]
    score = (counts[COMPLIANT] + 0.5 * counts[PARTIAL]) / assessed if assessed else 0.0
    return {"total": total, "assessed": assessed, "coverage": assessed / total if total else 0.0,
            "score": score, **counts}


def summarize_by_group(controls: list[ControlResult], kind: str = "control") -> dict[str, dict[str, Any]]:
    groups: dict[str, list[ControlResult]] = {}
    for c in controls:
        if c.kind == kind:
            groups.setdefault(c.group, []).append(c)
    return {g: summarize(rows, kind) for g, rows in groups.items()}


# ---------------------------------------------------------------- SOC 2 Type II view
def operating_effectiveness(framework: Framework, checks: list[Check],
                            history: list[dict]) -> dict[str, Any]:
    """Assess controls across an observation period of snapshots (SOC 2 Type II style).

    For every snapshot the control status is computed. A control "operated effectively"
    over the period only if it was compliant in every snapshot where it was assessed.
    Exceptions are the number of snapshots where it was assessed but not compliant.
    """
    history = sorted(history, key=snapshot_date)
    per_snapshot = []
    timeline = []
    for snap in history:
        rows = rollup(framework, checks, evaluate_snapshot(checks, snap))
        per_snapshot.append({r.control_id: r for r in rows if r.kind == "control"})
        s = summarize(rows)
        timeline.append({"date": snapshot_date(snap).isoformat(), "score": s["score"],
                         "coverage": s["coverage"]})
    controls = {}
    for ctrl in framework.assessable():
        statuses = [snap[ctrl.id].status for snap in per_snapshot if ctrl.id in snap]
        assessed = [s for s in statuses if s != NOT_ASSESSED]
        exceptions = sum(s != COMPLIANT for s in assessed)
        controls[ctrl.id] = {
            "group": ctrl.group,
            "category": ctrl.category,
            "assessed_periods": len(assessed),
            "exceptions": exceptions,
            "effective": bool(assessed) and exceptions == 0,
            "pass_rate": (len(assessed) - exceptions) / len(assessed) if assessed else None,
        }
    start = timeline[0]["date"] if timeline else None
    end = timeline[-1]["date"] if timeline else None
    return {"period_start": start, "period_end": end, "snapshots": len(history),
            "timeline": timeline, "controls": controls}


def to_dict(obj: Any) -> Any:
    if isinstance(obj, list):
        return [to_dict(o) for o in obj]
    if hasattr(obj, "__dataclass_fields__"):
        return asdict(obj)
    return obj
