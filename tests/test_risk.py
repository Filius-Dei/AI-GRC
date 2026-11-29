import pytest

from grc_ai.engine import CheckResult
from grc_ai.risk import build_register, evidence_gaps, rating

from .test_engine import make_check


@pytest.mark.parametrize("score,band", [(1, "Low"), (4, "Low"), (5, "Medium"), (9, "Medium"), (10, "High"),
                                        (16, "High"), (20, "Critical"), (25, "Critical")])
def test_rating_bands(score, band):
    assert rating(score) == band


def _fail(chk):
    return CheckResult(check_id=chk.id, title=chk.title, source=chk.source, status="fail", observed=0, expected=1)


def test_ranking_score_then_breadth_then_effort():
    wide = {"iso27001_2022": ("A.5.1", "A.5.2"), "nist_csf_2_0": ("GV.PO-01",), "soc2_tsc_2017": ("CC5.3",)}
    narrow = {"iso27001_2022": ("A.5.1",), "nist_csf_2_0": (), "soc2_tsc_2017": ()}
    checks = [
        make_check("LOW", li=2, im=2, maps=narrow),
        make_check("TIE-NARROW", li=4, im=4, maps=narrow),
        make_check("TIE-WIDE-HARD", li=4, im=4, maps=wide, effort=3),
        make_check("TIE-WIDE-EASY", li=4, im=4, maps=wide, effort=1),
        make_check("CRIT", li=4, im=5, maps=narrow),
    ]
    reg = build_register(checks, [_fail(c) for c in checks])
    assert [r.check_id for r in reg] == ["CRIT", "TIE-WIDE-EASY", "TIE-WIDE-HARD", "TIE-NARROW", "LOW"]
    assert [r.rank for r in reg] == [1, 2, 3, 4, 5]
    assert reg[0].rating == "Critical" and reg[0].target_days == 30
    assert reg[1].breadth == 4


def test_only_failures_become_risks_and_gaps_are_separate():
    a, b, c = make_check("A"), make_check("B"), make_check("C")
    results = [CheckResult("A", "a", "github", "pass", True, None),
               CheckResult("B", "b", "github", "fail", False, None),
               CheckResult("C", "c", "github", "not_collected", None, None, "evidence not collected")]
    assert [r.check_id for r in build_register([a, b, c], results)] == ["B"]
    assert [g["check_id"] for g in evidence_gaps([a, b, c], results)] == ["C"]
