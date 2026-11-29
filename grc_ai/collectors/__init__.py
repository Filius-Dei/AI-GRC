"""Evidence collectors and snapshot helpers."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml


def load_attestations(path: str | Path) -> dict[str, Any]:
    """Load organizational evidence (policies, HR, process records) from a YAML file.

    Keys are flattened with an "attest." prefix, for example
    policy: {infosec_policy_approved: 2026-03-01} -> attest.policy.infosec_policy_approved
    """
    with open(path, encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    evidence: dict[str, Any] = {}

    def walk(prefix: str, node: Any) -> None:
        if isinstance(node, dict) and not {"value", "evidence_ref"} & set(node):
            for k, v in node.items():
                walk(f"{prefix}.{k}", v)
        elif isinstance(node, dict):  # {value: ..., evidence_ref: ...}
            evidence[prefix] = _normalize(node.get("value"))
        else:
            evidence[prefix] = _normalize(node)

    for k, v in raw.get("attestations", raw).items():
        walk(f"attest.{k}", v)
    return {"evidence": evidence, "errors": {}, "subject": {"attestation_file": str(path)}}


def _normalize(v: Any) -> Any:
    if hasattr(v, "isoformat"):
        return v.isoformat()
    return v


def build_snapshot(parts: list[dict[str, Any]], organization: str, collected_at: datetime | None = None,
                   synthetic: bool = False) -> dict[str, Any]:
    snap = {
        "schema": "ai-grc/evidence-snapshot/v1",
        "organization": organization,
        "collected_at": (collected_at or datetime.now(timezone.utc)).isoformat(timespec="seconds"),
        "synthetic": synthetic,
        "subject": {},
        "evidence": {},
        "errors": {},
    }
    for p in parts:
        snap["subject"].update(p.get("subject", {}))
        snap["evidence"].update(p.get("evidence", {}))
        snap["errors"].update(p.get("errors", {}))
    return snap


def save_snapshot(snapshot: dict[str, Any], directory: str | Path) -> Path:
    d = Path(directory)
    d.mkdir(parents=True, exist_ok=True)
    stamp = snapshot["collected_at"][:19].replace(":", "").replace("-", "")
    path = d / f"snapshot-{stamp}.json"
    path.write_text(json.dumps(snapshot, indent=2, sort_keys=True), encoding="utf-8")
    return path


def load_history(directory: str | Path) -> list[dict[str, Any]]:
    d = Path(directory)
    if not d.exists():
        return []
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(d.glob("snapshot-*.json"))]
