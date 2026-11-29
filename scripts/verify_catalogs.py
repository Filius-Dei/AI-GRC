"""Cross-check this project's framework catalogs against an independent source.

Downloads the machine readable framework libraries published by the open source
CISO Assistant project (intuitem/ciso-assistant-community) and compares control
identifiers (and, for NIST CSF 2.0, the official subcategory text).

    python scripts/verify_catalogs.py

Exit code 0 means every identifier matches. Title differences for ISO controls are
printed for review; they are expected only where the two sources capitalize or
hyphenate differently.
"""

from __future__ import annotations

import sys
from pathlib import Path

import requests
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from grc_ai.catalogs import load_framework  # noqa: E402

BASE = "https://raw.githubusercontent.com/intuitem/ciso-assistant-community/main/backend/library/libraries/"


def fetch(name: str) -> list[dict]:
    r = requests.get(BASE + name, timeout=60)
    r.raise_for_status()
    return yaml.safe_load(r.text)["objects"]["framework"]["requirement_nodes"]


def main() -> int:
    failures = 0

    # ISO/IEC 27001:2022 Annex A and clauses
    nodes = fetch("iso27001-2022.yaml")
    ref = {n["ref_id"]: n.get("name", "") for n in nodes if n.get("ref_id")}
    ours = load_framework("iso27001_2022").by_id()
    annex_ref = {k for k in ref if k.startswith("A.") and k.count(".") == 2}
    annex_ours = {k for k in ours if k.startswith("A.")}
    failures += report("ISO 27001:2022 Annex A ids", annex_ours, annex_ref)
    clause_ref = {k for k in ref if k[0].isdigit() and k.count(".") == 1 and int(k.split(".")[0]) >= 4}
    clause_ours = {k for k, c in ours.items() if c.kind == "clause"}
    failures += report("ISO 27001:2022 clause ids", clause_ours, clause_ref)
    for k in sorted(annex_ours & annex_ref, key=lambda s: [int(x) for x in s[2:].split(".")]):
        if ours[k].title.lower().replace("-", " ") != ref[k].lower().replace("-", " "):
            print(f"  note: {k} title ours={ours[k].title!r} reference={ref[k]!r}")

    # NIST CSF 2.0
    nodes = fetch("nist-csf-2.0.yaml")
    ref = {n["ref_id"]: " ".join(n.get("description", "").split()) for n in nodes if n.get("assessable")}
    ours = {c.id: c.title for c in load_framework("nist_csf_2_0").assessable()}
    failures += report("NIST CSF 2.0 subcategory ids", set(ours), set(ref))
    text_diff = [k for k in ours if k in ref and ours[k] != ref[k]]
    print(f"NIST CSF 2.0 subcategory text: {len(ours) - len(text_diff)}/{len(ours)} identical")
    failures += len(text_diff)

    # SOC 2 Trust Services Criteria
    nodes = fetch("soc2_2017_with_rev_2022.yaml")
    ref_ids = {n["ref_id"] for n in nodes if n.get("ref_id") and n["ref_id"].count(".") == 1
               and not n["ref_id"].endswith(".0") and n["ref_id"][0] in "CAP"}
    ours_ids = {c.id for c in load_framework("soc2_tsc_2017").assessable()}
    failures += report("SOC 2 criteria ids", ours_ids, ref_ids)

    print("RESULT:", "all identifiers match" if not failures else f"{failures} difference(s)")
    return 1 if failures else 0


def report(label: str, ours: set[str], ref: set[str]) -> int:
    missing, extra = sorted(ref - ours), sorted(ours - ref)
    status = "OK" if not missing and not extra else "MISMATCH"
    print(f"{label}: ours={len(ours)} reference={len(ref)} {status}")
    if missing:
        print("  missing:", ", ".join(missing))
    if extra:
        print("  extra:", ", ".join(extra))
    return len(missing) + len(extra)


if __name__ == "__main__":
    raise SystemExit(main())
