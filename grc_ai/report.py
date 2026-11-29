"""Assemble the full analysis and write report artifacts.

Outputs (in the chosen directory)
  index.html          human readable report with charts
  report.md           Markdown version of the summary and risk register
  risk_register.csv   ranked risk register
  results.json        machine readable results (checks, controls, summaries, risks, Type II view)
  charts/*.png        charts
"""

from __future__ import annotations

import csv
import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import markdown as md
from jinja2 import Environment, FileSystemLoader, select_autoescape

from . import __version__, charts, engine
from .ai_analyst import ai_narrative, build_payload
from .catalogs import FRAMEWORK_LABELS, load_checks, load_framework, load_frameworks
from .risk import build_register, evidence_gaps

TEMPLATES = Path(__file__).parent / "templates"
SOC2_CATEGORY_ORDER = ["CC1", "CC2", "CC3", "CC4", "CC5", "CC6", "CC7", "CC8", "CC9", "A1", "C1", "PI1",
                       "P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8"]


def analyze(history: list[dict]) -> dict[str, Any]:
    if not history:
        raise ValueError("no evidence snapshots to analyze")
    history = sorted(history, key=engine.snapshot_date)
    latest = history[-1]
    checks = load_checks()
    frameworks = load_frameworks()
    results = engine.evaluate_snapshot(checks, latest)

    summary, controls, groups, clauses = {}, {}, {}, None
    for fid, fw in frameworks.items():
        rows = engine.rollup(fw, checks, results)
        controls[fid] = rows
        summary[fid] = {"label": FRAMEWORK_LABELS[fid], **engine.summarize(rows)}
        groups[fid] = engine.summarize_by_group(rows)
        if fid == "iso27001_2022":
            clauses = engine.summarize(rows, "clause")
    # CSF by Function and SOC 2 by criteria series use the category prefix
    csf_rows = controls["nist_csf_2_0"]
    groups["nist_csf_2_0"] = {g: engine.summarize([c for c in csf_rows if c.group == g])
                              for g in ["GV", "ID", "PR", "DE", "RS", "RC"]}
    soc_fw = frameworks["soc2_tsc_2017"]
    soc_cat = {c.id: c.category for c in soc_fw.controls}
    soc_rows = controls["soc2_tsc_2017"]
    groups["soc2_series"] = {s: engine.summarize([c for c in soc_rows if soc_cat[c.control_id] == s])
                             for s in SOC2_CATEGORY_ORDER}

    register = [asdict(r) for r in build_register(checks, results)]
    gaps = evidence_gaps(checks, results)
    type2 = engine.operating_effectiveness(soc_fw, checks, history) if len(history) > 1 else None
    timelines = {fid: engine.operating_effectiveness(fw, checks, history)["timeline"]
                 for fid, fw in frameworks.items()} if len(history) > 1 else {}
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "tool_version": __version__,
        "organization": latest.get("organization", ""),
        "synthetic": bool(latest.get("synthetic")),
        "subject": latest.get("subject", {}),
        "as_of": engine.snapshot_date(latest).isoformat(),
        "snapshots": len(history),
        "collection_errors": latest.get("errors", {}),
        "checks": [asdict(r) for r in results],
        "check_meta": {c.id: {"rationale": c.rationale, "remediation": c.remediation,
                              "operator": c.operator, "evidence": c.evidence,
                              "mappings": {k: list(v) for k, v in c.mappings.items()}} for c in checks},
        "summary": summary,
        "iso_clauses": clauses,
        "groups": groups,
        "controls": {fid: [asdict(c) for c in rows] for fid, rows in controls.items()},
        "register": register,
        "evidence_gaps": gaps,
        "type2": type2,
        "timelines": timelines,
    }


def render(analysis: dict[str, Any], out_dir: str | Path, use_ai: bool = True) -> Path:
    out = Path(out_dir)
    chart_dir = out / "charts"
    out.mkdir(parents=True, exist_ok=True)

    payload = build_payload(analysis["summary"], analysis["register"], analysis["evidence_gaps"], analysis["type2"])
    if use_ai:
        narrative, engine_name = ai_narrative(payload)
    else:
        from .ai_analyst import deterministic_narrative  # noqa: PLC0415
        narrative, engine_name = deterministic_narrative(payload), "deterministic"
    analysis["narrative_markdown"] = narrative
    analysis["narrative_engine"] = engine_name

    soc = load_framework("soc2_tsc_2017")
    soc_cats = {c.category: c.category_name for c in soc.controls}
    g = analysis["groups"]
    files = {
        "framework_scores": charts.framework_scores(analysis["summary"], chart_dir),
        "control_status": charts.status_breakdown(analysis["summary"], chart_dir),
        "iso_themes": charts.group_scores(g["iso27001_2022"], "ISO/IEC 27001:2022 Annex A by theme",
                                          ["Organizational", "People", "Physical", "Technological"],
                                          charts.FRAMEWORK_COLORS["iso27001_2022"], chart_dir, "iso_themes.png",
                                          {k: f"{k} (A.{i})" for i, k in zip((5, 6, 7, 8), ("Organizational", "People", "Physical", "Technological"))}),
        "csf_functions": charts.csf_functions(g["nist_csf_2_0"], chart_dir),
        "soc2_series": charts.group_scores(g["soc2_series"], "SOC 2 Trust Services Criteria by series",
                                           SOC2_CATEGORY_ORDER, charts.FRAMEWORK_COLORS["soc2_tsc_2017"], chart_dir,
                                           "soc2_series.png", {k: f"{k} {v}" for k, v in soc_cats.items()}),
        "risk_heatmap": charts.risk_heatmap(analysis["register"], chart_dir),
        "risk_ranking": charts.risk_ranking(analysis["register"], chart_dir),
        "check_results": charts.check_results(analysis["checks"], chart_dir),
    }
    if analysis["timelines"]:
        files["posture_trend"] = charts.trend(analysis["timelines"], FRAMEWORK_LABELS, chart_dir)
    if analysis["type2"]:
        files["soc2_type2"] = charts.soc2_type2(analysis["type2"], [(k, soc_cats[k]) for k in SOC2_CATEGORY_ORDER],
                                                chart_dir)
    analysis["charts"] = {k: f"charts/{v}" for k, v in files.items()}

    (out / "results.json").write_text(json.dumps(analysis, indent=2, default=str), encoding="utf-8")
    _write_csv(analysis["register"], out / "risk_register.csv")
    (out / "report.md").write_text(_markdown(analysis), encoding="utf-8")

    env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=select_autoescape(["html"]))
    env.filters["pct"] = lambda v: f"{v * 100:.0f}%"
    frameworks = load_frameworks()
    html = env.get_template("report.html.j2").render(
        a=analysis, narrative_html=md.markdown(narrative, extensions=["tables"]),
        frameworks=frameworks, labels=FRAMEWORK_LABELS,
        status_labels=charts.STATUS_LABELS, rating_colors=charts.RATING_COLORS)
    (out / "index.html").write_text(html, encoding="utf-8")
    return out


def _write_csv(register: list[dict], path: Path) -> None:
    cols = ["rank", "risk_id", "check_id", "title", "rating", "score", "likelihood", "impact", "breadth",
            "effort", "owner", "target_days", "observed", "iso27001_2022", "nist_csf_2_0", "soc2_tsc_2017",
            "remediation", "statement"]
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for r in register:
            row = {k: r.get(k) for k in cols}
            for fid in ("iso27001_2022", "nist_csf_2_0", "soc2_tsc_2017"):
                row[fid] = "; ".join(r["controls"].get(fid, []))
            w.writerow(row)


def _markdown(a: dict[str, Any]) -> str:
    lines = [f"# GRC assessment: {a['organization']}", ""]
    if a["synthetic"]:
        lines += ["> **Synthetic demo data.** This report is generated from a fictional organization to "
                  "demonstrate the tool. It describes no real company.", ""]
    lines += [f"As of **{a['as_of']}** from {a['snapshots']} evidence snapshot(s). Narrative engine: "
              f"`{a['narrative_engine']}`.", "", "| Framework | Score | Assessed | Coverage | Compliant | Partial | "
              "Non compliant | Not assessed |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for v in a["summary"].values():
        lines.append(f"| {v['label']} | {v['score'] * 100:.0f}% | {v['assessed']}/{v['total']} | "
                     f"{v['coverage'] * 100:.0f}% | {v['compliant']} | {v['partial']} | {v['non_compliant']} | "
                     f"{v['not_assessed']} |")
    lines += ["", a["narrative_markdown"], "", "## Risk register (ranked)", "",
              "| Rank | ID | Control gap (requirement not met) | Rating | Score (L x I) | Controls | Effort | Owner | Target |",
              "|---:|---|---|---|---:|---:|---|---|---|"]
    for r in a["register"]:
        lines.append(f"| {r['rank']} | {r['risk_id']} | {r['title']} | {r['rating']} | {r['score']} "
                     f"({r['likelihood']} x {r['impact']}) | {r['breadth']} | {r['effort']} | {r['owner']} | "
                     f"{r['target_days']} days |")
    lines.append("")
    return "\n".join(lines)


def write_landing(site_dir: str | Path) -> Path:
    """Write site/index.html linking to every report found in site sub-directories."""
    site = Path(site_dir)
    entries = []
    for sub in sorted(p for p in site.iterdir() if (p / "results.json").exists()):
        data = json.loads((sub / "results.json").read_text(encoding="utf-8"))
        entries.append({"href": f"{sub.name}/index.html", "name": sub.name, "org": data["organization"],
                        "as_of": data["as_of"], "synthetic": data["synthetic"], "risks": len(data["register"]),
                        "summary": data["summary"], "snapshots": data["snapshots"]})
    env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=select_autoescape(["html"]))
    env.filters["pct"] = lambda v: f"{v * 100:.0f}%"
    path = site / "index.html"
    path.write_text(env.get_template("landing.html.j2").render(entries=entries, version=__version__), encoding="utf-8")
    return path
