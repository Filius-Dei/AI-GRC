import csv
import json

from grc_ai.collectors.demo import FAILING, NOT_SUPPLIED, generate_history
from grc_ai.report import analyze, render


def test_demo_end_to_end(tmp_path, monkeypatch):
    monkeypatch.setenv("GRC_AI_DISABLE", "1")
    history = generate_history()
    assert len(history) == 12 and all(s["synthetic"] for s in history)
    analysis = analyze(history)
    out = render(analysis, tmp_path, use_ai=True)

    for name in ("index.html", "report.md", "risk_register.csv", "results.json"):
        assert (out / name).exists()
    for chart in analysis["charts"].values():
        assert (out / chart).stat().st_size > 5000

    # the latest month's failures are exactly the demo scenario's failures
    latest_failing = {cid for cid, months in FAILING.items() if 11 in months}
    failed = {c["check_id"] for c in analysis["checks"] if c["status"] == "fail"}
    assert failed == latest_failing
    assert {g["check_id"] for g in analysis["evidence_gaps"]} == NOT_SUPPLIED

    # register is sorted and numbered consistently
    reg = analysis["register"]
    assert [r["rank"] for r in reg] == list(range(1, len(reg) + 1))
    keys = [(-r["score"], -r["breadth"]) for r in reg]
    assert keys == sorted(keys)
    assert reg[0]["check_id"] == "AWS-09" and reg[0]["rating"] == "Critical"

    with (out / "risk_register.csv").open() as fh:
        assert len(list(csv.DictReader(fh))) == len(reg)
    data = json.loads((out / "results.json").read_text())
    assert data["narrative_engine"] == "deterministic"
    assert data["synthetic"] is True
    html = (out / "index.html").read_text()
    assert "Synthetic demo data" in html and "R-001" in html

    # summary arithmetic is internally consistent
    for s in analysis["summary"].values():
        assert s["compliant"] + s["partial"] + s["non_compliant"] + s["not_assessed"] == s["total"]
        assert 0 <= s["score"] <= 1 and 0 <= s["coverage"] <= 1
