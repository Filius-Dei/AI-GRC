"""Synthetic demo dataset.

Generates twelve monthly evidence snapshots for a FICTIONAL organization, so the
report, charts, risk register and SOC 2 Type II period view can be demonstrated
without access to real systems. Every snapshot is marked "synthetic": true.

The scenario is explicit and deterministic (no randomness): FAILING lists the months
(0 = oldest, 11 = latest) in which each check fails, which models remediation
(failures that stop) and regressions (failures that appear later).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from ..catalogs import Check, load_checks
from . import build_snapshot

ORG = "Acme Analytics (fictional demo organization)"
MONTHS = 12
ALL = list(range(MONTHS))

# check id -> months in which the check fails
FAILING: dict[str, list[int]] = {
    "GH-02": [0, 1, 2],             # PR reviews introduced in month 3
    "GH-08": [8, 9, 10, 11],        # new critical CVEs in dependencies, not yet patched
    "GH-10": [10, 11],              # new SAST findings
    "GH-11": [0, 1, 2, 3, 4, 5],    # secret scanning enabled in month 6
    "GH-12": ALL,                   # workflows lack explicit permissions
    "GH-13": ALL,                   # actions referenced by tag, not SHA
    "GH-14": ALL,                   # low commit signing adoption
    "GH-16": [0, 1, 2, 3],          # org 2FA enforced in month 4
    "AWS-03": [6, 7, 11],           # console users without MFA (regression)
    "AWS-04": ALL,                  # weak password policy
    "AWS-05": ALL,                  # stale access keys
    "AWS-07": ALL,                  # log file validation off
    "AWS-09": [0, 1, 2, 3, 4, 10, 11],  # enabled in month 5, disabled again in month 10 (regression)
    "AWS-13": ALL,                  # no AWS Backup plans
    "ATT-02": [11],                 # annual training campaign behind schedule
    "ATT-05": [0, 1, 2, 3, 4, 5, 6],  # first tabletop in month 7
    "ATT-06": ALL,                  # DR never tested
    "ATT-07": [4, 5],               # one quarterly access review missed
    "ATT-09": [9, 10, 11],          # vendor reviews fell behind
    "ATT-12": ALL,                  # no internal audit yet
    "ATT-20": ALL,                  # endpoint coverage below target
}
# checks with no evidence supplied in the demo (shown as evidence gaps)
NOT_SUPPLIED = {"ATT-19", "ATT-21"}

# Observed values for failing numeric checks (more realistic than the bare threshold).
FAIL_VALUES = {
    "GH-02": 0, "GH-08": 3, "GH-10": 2, "GH-12": 4, "GH-13": 9, "GH-14": 0.34,
    "AWS-03": 2, "AWS-04": 8, "AWS-05": 5, "AWS-13": 0,
    "ATT-02": 88, "ATT-09": 75, "ATT-20": 91,
}
PASS_VALUES = {"GH-14": 0.92, "ATT-02": 97, "ATT-03": 100, "ATT-08": 100, "ATT-09": 100, "ATT-20": 98}


def _value(check: Check, failing: bool, as_of: datetime):
    op, exp = check.operator, check.expected
    if op == "is_true":
        return not failing
    if op == "is_false":
        return failing
    if op == "age_days_lte":
        days = int(exp) + 150 if failing else max(10, int(exp) // 3)
        return (as_of - timedelta(days=days)).date().isoformat()
    if failing:
        if check.id in FAIL_VALUES:
            return FAIL_VALUES[check.id]
        return exp - 1 if op == "gte" else exp + 1
    if check.id in PASS_VALUES:
        return PASS_VALUES[check.id]
    return exp


def _months_before(d: datetime, n: int) -> datetime:
    """Same day of month, n calendar months earlier (day clamped to 28 to stay valid)."""
    if n == 0:
        return d
    y, m = divmod(d.year * 12 + (d.month - 1) - n, 12)
    return d.replace(year=y, month=m + 1, day=min(d.day, 28))


def generate_history(end: datetime | None = None, checks: list[Check] | None = None) -> list[dict]:
    checks = checks or load_checks()
    end = end or datetime.now(timezone.utc).replace(hour=12, minute=0, second=0, microsecond=0)
    history = []
    for m in range(MONTHS):
        as_of = _months_before(end, MONTHS - 1 - m)
        evidence = {}
        for chk in checks:
            if chk.id in NOT_SUPPLIED:
                continue
            evidence[chk.evidence] = _value(chk, m in FAILING.get(chk.id, []), as_of)
        part = {"evidence": evidence, "errors": {}, "subject": {
            "github_repo": "acme-analytics/platform (fictional)", "aws_account": "000000000000 (fictional)"}}
        history.append(build_snapshot([part], ORG, collected_at=as_of, synthetic=True))
    return history
