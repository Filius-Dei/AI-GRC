"""Load framework catalogs and the evidence check library."""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

DATA_DIR = Path(__file__).parent / "data"
FRAMEWORK_FILES = {
    "iso27001_2022": "iso27001_2022.yaml",
    "nist_csf_2_0": "nist_csf_2_0.yaml",
    "soc2_tsc_2017": "soc2_tsc_2017.yaml",
}
FRAMEWORK_LABELS = {
    "iso27001_2022": "ISO/IEC 27001:2022",
    "nist_csf_2_0": "NIST CSF 2.0",
    "soc2_tsc_2017": "SOC 2 (TSC 2017)",
}
OPERATORS = {"is_true", "is_false", "eq", "gte", "lte", "age_days_lte"}


@dataclass(frozen=True)
class Control:
    id: str
    title: str
    group: str
    category: str = ""
    category_name: str = ""
    kind: str = "control"  # "control" or "clause" (ISO ISMS clauses 4 to 10)


@dataclass
class Framework:
    id: str
    name: str
    version: str
    publisher: str
    source_url: str
    text_notice: str
    controls: list[Control]
    groups: list[str] = field(default_factory=list)

    def by_id(self) -> dict[str, Control]:
        return {c.id: c for c in self.controls}

    def assessable(self) -> list[Control]:
        """Controls scored in the headline numbers (ISO clauses are reported separately)."""
        return [c for c in self.controls if c.kind == "control"]


@dataclass(frozen=True)
class Check:
    id: str
    title: str
    source: str
    evidence: str
    operator: str
    likelihood: int
    impact: int
    effort: int
    rationale: str
    remediation: str
    mappings: dict[str, tuple[str, ...]]
    expected: Any = None


def _load_yaml(path: Path) -> Any:
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


@lru_cache(maxsize=None)
def load_framework(framework_id: str) -> Framework:
    raw = _load_yaml(DATA_DIR / "frameworks" / FRAMEWORK_FILES[framework_id])
    controls = [
        Control(
            id=c["id"],
            title=c["title"],
            group=c["group"],
            category=c.get("category", ""),
            category_name=c.get("category_name", ""),
        )
        for c in raw["controls"]
    ]
    for c in raw.get("clauses", []):
        controls.append(Control(id=c["id"], title=c["title"], group=c["group"],
                                category=c.get("category", ""), kind="clause"))
    return Framework(
        id=raw["id"],
        name=raw["framework"],
        version=raw["version"],
        publisher=raw["publisher"],
        source_url=raw["source_url"],
        text_notice=raw["text_notice"],
        controls=controls,
        groups=[g["id"] for g in raw.get("groups", [])],
    )


def load_frameworks() -> dict[str, Framework]:
    return {fid: load_framework(fid) for fid in FRAMEWORK_FILES}


def load_checks(path: Path | None = None) -> list[Check]:
    raw = _load_yaml(path or DATA_DIR / "checks.yaml")
    checks = []
    for c in raw["checks"]:
        checks.append(
            Check(
                id=c["id"],
                title=c["title"],
                source=c["source"],
                evidence=c["evidence"],
                operator=c["operator"],
                expected=c.get("expected"),
                likelihood=int(c["likelihood"]),
                impact=int(c["impact"]),
                effort=int(c["effort"]),
                rationale=c["rationale"],
                remediation=c["remediation"],
                mappings={k: tuple(str(x) for x in v) for k, v in c["mappings"].items()},
            )
        )
    return checks


def validate_library(checks: list[Check] | None = None) -> list[str]:
    """Return a list of problems in the check library (empty means valid)."""
    checks = checks if checks is not None else load_checks()
    frameworks = load_frameworks()
    problems: list[str] = []
    seen: set[str] = set()
    for chk in checks:
        if chk.id in seen:
            problems.append(f"{chk.id}: duplicate check id")
        seen.add(chk.id)
        if chk.operator not in OPERATORS:
            problems.append(f"{chk.id}: unknown operator {chk.operator!r}")
        if chk.operator in {"eq", "gte", "lte", "age_days_lte"} and chk.expected is None:
            problems.append(f"{chk.id}: operator {chk.operator} needs an expected value")
        for name, value in (("likelihood", chk.likelihood), ("impact", chk.impact)):
            if not 1 <= value <= 5:
                problems.append(f"{chk.id}: {name} must be 1..5")
        if not 1 <= chk.effort <= 3:
            problems.append(f"{chk.id}: effort must be 1..3")
        if set(chk.mappings) != set(FRAMEWORK_FILES):
            problems.append(f"{chk.id}: mappings must list all three frameworks")
        for fid, ids in chk.mappings.items():
            known = frameworks[fid].by_id() if fid in frameworks else {}
            for cid in ids:
                if cid not in known:
                    problems.append(f"{chk.id}: {fid} control {cid!r} does not exist")
    return problems
