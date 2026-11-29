from datetime import date

import pytest

from grc_ai import engine
from grc_ai.catalogs import Check, Control, Framework


def make_check(cid="T-1", op="is_true", expected=None, key="x", maps=None, li=3, im=3, effort=1):
    return Check(id=cid, title=f"check {cid}", source="github", evidence=key, operator=op, expected=expected,
                 likelihood=li, impact=im, effort=effort, rationale="r", remediation="fix",
                 mappings=maps or {"iso27001_2022": ("A.5.1",), "nist_csf_2_0": ("GV.PO-01",), "soc2_tsc_2017": ("CC5.3",)})


AS_OF = date(2026, 6, 30)


@pytest.mark.parametrize("op,expected,value,status", [
    ("is_true", None, True, "pass"),
    ("is_true", None, False, "fail"),
    ("is_true", None, "yes", "fail"),      # only a real boolean True passes
    ("is_false", None, False, "pass"),
    ("is_false", None, True, "fail"),
    ("eq", "on", "on", "pass"),
    ("gte", 14, 14, "pass"),
    ("gte", 14, 13, "fail"),
    ("lte", 0, 0, "pass"),
    ("lte", 0, 2, "fail"),
    ("gte", 1, "abc", "fail"),             # wrong type is a failure, never a pass
    ("age_days_lte", 90, "2026-04-01", "pass"),   # 90 days
    ("age_days_lte", 90, "2026-03-31", "fail"),   # 91 days
    ("age_days_lte", 90, "2026-07-15", "fail"),   # future date is invalid evidence
    ("age_days_lte", 90, "not a date", "fail"),
])
def test_operators(op, expected, value, status):
    r = engine.evaluate_check(make_check(op=op, expected=expected), {"x": value}, AS_OF)
    assert r.status == status


def test_missing_evidence_is_not_collected():
    assert engine.evaluate_check(make_check(), {}, AS_OF).status == "not_collected"
    assert engine.evaluate_check(make_check(), {"x": None}, AS_OF).status == "not_collected"


def _fw():
    return Framework(id="iso27001_2022", name="t", version="t", publisher="t", source_url="", text_notice="",
                     controls=[Control("A.5.1", "a", "Organizational"), Control("A.5.2", "b", "Organizational"),
                               Control("A.5.3", "c", "Organizational"), Control("A.5.4", "d", "Organizational")])


def test_rollup_and_summary():
    m = lambda *ids: {"iso27001_2022": ids, "nist_csf_2_0": (), "soc2_tsc_2017": ()}  # noqa: E731
    checks = [make_check("C1", key="a", maps=m("A.5.1", "A.5.2")),
              make_check("C2", key="b", maps=m("A.5.2", "A.5.3")),
              make_check("C3", key="c", maps=m("A.5.3"))]
    results = engine.evaluate_snapshot(checks, {"collected_at": "2026-06-30", "evidence": {"a": True, "b": False}})
    rows = {r.control_id: r for r in engine.rollup(_fw(), checks, results)}
    assert rows["A.5.1"].status == "compliant"
    assert rows["A.5.2"].status == "partial"
    assert rows["A.5.3"].status == "non_compliant"   # C3 not collected is ignored, C2 failed
    assert rows["A.5.4"].status == "not_assessed"
    s = engine.summarize(list(rows.values()))
    assert (s["total"], s["assessed"], s["compliant"], s["partial"], s["non_compliant"]) == (4, 3, 1, 1, 1)
    assert s["score"] == pytest.approx(1.5 / 3)
    assert s["coverage"] == pytest.approx(0.75)


def test_operating_effectiveness_counts_exceptions():
    m = {"iso27001_2022": ("A.5.1",), "nist_csf_2_0": (), "soc2_tsc_2017": ()}
    checks = [make_check("C1", key="a", maps=m)]
    history = [{"collected_at": f"2026-0{i}-15", "evidence": {"a": v}} for i, v in enumerate([True, False, True], 1)]
    oe = engine.operating_effectiveness(_fw(), checks, history)
    c = oe["controls"]["A.5.1"]
    assert (c["assessed_periods"], c["exceptions"], c["effective"]) == (3, 1, False)
    assert oe["controls"]["A.5.2"]["effective"] is False  # never assessed is never "effective"
    assert oe["period_start"] == "2026-01-15" and oe["period_end"] == "2026-03-15"
