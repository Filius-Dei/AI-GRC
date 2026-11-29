"""Narrative analysis of assessment results.

If an Anthropic API key (or other credential the Anthropic SDK can resolve) is
available and the `anthropic` package is installed, Claude writes the executive
summary and remediation plan from the computed results. Otherwise a deterministic
summary is generated from the same numbers, so reports are always reproducible.

The model only receives aggregated results (scores, failing check titles, risk
ratings). It never receives raw evidence, credentials or tokens.
"""

from __future__ import annotations

import json
import os
from typing import Any

MODEL = os.environ.get("GRC_AI_MODEL", "claude-opus-5-5")

SYSTEM_PROMPT = """You are a senior GRC (governance, risk and compliance) analyst.
You receive automated control assessment results for ISO/IEC 27001:2022, NIST CSF 2.0 and SOC 2.
Write for a security leadership audience. Use only facts present in the JSON you are given;
do not invent controls, numbers, vendors or findings. Be explicit that automated evidence covers
only part of each framework and that certification or attestation requires an accredited
certification body (ISO 27001) or a licensed CPA firm (SOC 2).

Return GitHub flavored Markdown with exactly these sections:
## Executive summary  (4 to 6 sentences)
## Top priorities  (numbered list of the 5 highest ranked risks, each with why it matters and the first remediation step)
## Framework observations  (one short paragraph per framework)
## Evidence gaps  (what could not be assessed automatically and what manual evidence to gather)"""


def build_payload(summary: dict[str, Any], register: list[dict], gaps: list[dict],
                  type2: dict[str, Any] | None) -> dict[str, Any]:
    return {
        "frameworks": summary,
        "top_risks": [{k: r[k] for k in ("rank", "risk_id", "title", "rating", "score", "likelihood",
                                         "impact", "breadth", "effort", "remediation", "controls")}
                      for r in register[:10]],
        "risk_count_by_rating": _count(register, "rating"),
        "evidence_gaps": gaps,
        "soc2_type2_period": None if not type2 else {
            "start": type2["period_start"], "end": type2["period_end"], "snapshots": type2["snapshots"],
            "controls_with_exceptions": sum(1 for c in type2["controls"].values() if c["exceptions"]),
            "controls_effective": sum(1 for c in type2["controls"].values() if c["effective"]),
        },
    }


def _count(rows: list[dict], key: str) -> dict[str, int]:
    out: dict[str, int] = {}
    for r in rows:
        out[r[key]] = out.get(r[key], 0) + 1
    return out


def ai_narrative(payload: dict[str, Any]) -> tuple[str, str]:
    """Return (markdown, engine). engine is the model id or "deterministic"."""
    if os.environ.get("GRC_AI_DISABLE") == "1":
        return deterministic_narrative(payload), "deterministic"
    try:
        import anthropic  # noqa: PLC0415
    except ImportError:
        return deterministic_narrative(payload), "deterministic"
    if not (os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")):
        return deterministic_narrative(payload), "deterministic"
    try:
        client = anthropic.Anthropic()
        response = client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            output_config={"effort": "high"},
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": "Assessment results:\n```json\n"
                       + json.dumps(payload, indent=2, default=str) + "\n```"}],
        )
        if response.stop_reason == "refusal":
            return deterministic_narrative(payload), "deterministic"
        text = "".join(b.text for b in response.content if b.type == "text").strip()
        if not text:
            return deterministic_narrative(payload), "deterministic"
        return text, response.model
    except (anthropic.APIError, TypeError) as exc:  # TypeError: SDK too old for these parameters
        print(f"[ai] Claude API unavailable ({type(exc).__name__}); using deterministic summary")
        return deterministic_narrative(payload), "deterministic"


def deterministic_narrative(p: dict[str, Any]) -> str:
    fw = p["frameworks"]
    lines = ["## Executive summary", ""]
    parts = [f"{v['label']} {v['score'] * 100:.0f}% of assessed controls met "
             f"({v['assessed']}/{v['total']} assessed, {v['coverage'] * 100:.0f}% coverage)"
             for v in fw.values()]
    counts = p["risk_count_by_rating"]
    total = sum(counts.values())
    order = ["Critical", "High", "Medium", "Low"]
    mix = ", ".join(f"{counts[k]} {k.lower()}" for k in order if counts.get(k))
    lines.append("Automated assessment results: " + "; ".join(parts) + ".")
    lines.append(f"The risk register holds {total} open risk{'s' if total != 1 else ''}"
                 + (f" ({mix})." if mix else "."))
    if p["top_risks"]:
        t = p["top_risks"][0]
        lines.append(f"The first priority is {t['risk_id']}: {t['title']} (score {t['score']}, {t['rating']}).")
    lines.append("Controls without automated evidence are reported as not assessed and need manual evidence; "
                 "this report does not replace an ISO/IEC 27001 certification audit or a SOC 2 examination by a licensed CPA firm.")
    lines += ["", "## Top priorities", ""]
    for r in p["top_risks"][:5]:
        lines.append(f"{r['rank']}. **{r['risk_id']} {r['title']}** ({r['rating']}, score {r['score']}, "
                     f"affects {r['breadth']} controls, effort {r['effort'].lower()}). First step: {r['remediation']}")
    lines += ["", "## Framework observations", ""]
    for v in fw.values():
        lines.append(f"**{v['label']}:** {v['compliant']} compliant, {v['partial']} partial, "
                     f"{v['non_compliant']} non compliant and {v['not_assessed']} not assessed of {v['total']} controls.")
        lines.append("")
    t2 = p.get("soc2_type2_period")
    if t2:
        lines.append(f"**SOC 2 Type II period view ({t2['start']} to {t2['end']}, {t2['snapshots']} snapshots):** "
                     f"{t2['controls_effective']} criteria operated without exceptions; "
                     f"{t2['controls_with_exceptions']} had at least one exception.")
        lines.append("")
    lines += ["## Evidence gaps", ""]
    if p["evidence_gaps"]:
        for g in p["evidence_gaps"]:
            lines.append(f"- {g['check_id']} {g['title']}: {g['reason']}")
    else:
        lines.append("- All configured checks returned evidence.")
    return "\n".join(lines)
