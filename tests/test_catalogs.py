"""Framework catalogs must match the published structure of each framework exactly."""

from collections import Counter

from grc_ai.catalogs import load_checks, load_framework, validate_library


def test_iso27001_2022_annex_a_structure():
    fw = load_framework("iso27001_2022")
    annex = fw.assessable()
    assert len(annex) == 93
    assert Counter(c.group for c in annex) == {"Organizational": 37, "People": 8, "Physical": 14, "Technological": 34}
    ids = [c.id for c in annex]
    assert ids[:2] == ["A.5.1", "A.5.2"] and ids[-1] == "A.8.34"
    assert len(set(ids)) == 93
    # controls new in the 2022 edition
    for new in ["A.5.7", "A.5.23", "A.5.30", "A.7.4", "A.8.9", "A.8.10", "A.8.11", "A.8.12", "A.8.16", "A.8.23", "A.8.28"]:
        assert new in fw.by_id()


def test_iso27001_2022_clauses():
    fw = load_framework("iso27001_2022")
    clauses = [c for c in fw.controls if c.kind == "clause"]
    assert len(clauses) == 23
    assert fw.by_id()["10.1"].title == "Continual improvement"  # 2022 edition order
    assert fw.by_id()["10.2"].title == "Nonconformity and corrective action"
    assert fw.by_id()["6.3"].title == "Planning of changes"  # added in 2022


def test_nist_csf_2_0_structure():
    fw = load_framework("nist_csf_2_0")
    subs = fw.assessable()
    assert len(subs) == 106
    assert Counter(c.group for c in subs) == {"GV": 31, "ID": 21, "PR": 22, "DE": 11, "RS": 13, "RC": 8}
    assert len({c.category for c in subs}) == 22
    ids = fw.by_id()
    # numbering gaps that exist in CSF 2.0 (withdrawn or moved during the 1.1 -> 2.0 revision)
    for absent in ["ID.AM-06", "PR.DS-03", "DE.CM-04", "DE.AE-01", "RS.AN-01", "RS.CO-01", "RC.CO-01"]:
        assert absent not in ids
    assert ids["GV.SC-10"].category_name == "Cybersecurity Supply Chain Risk Management"
    assert ids["PR.DS-11"].title == "Backups of data are created, protected, maintained, and tested"


def test_soc2_tsc_structure():
    fw = load_framework("soc2_tsc_2017")
    crit = fw.assessable()
    assert len(crit) == 61
    assert Counter(c.group for c in crit) == {"Security": 33, "Availability": 3, "Confidentiality": 2,
                                              "Processing Integrity": 5, "Privacy": 18}
    cc_series = Counter(c.category for c in crit if c.id.startswith("CC"))
    assert cc_series == {"CC1": 5, "CC2": 3, "CC3": 4, "CC4": 2, "CC5": 3, "CC6": 8, "CC7": 5, "CC8": 1, "CC9": 2}


def test_check_library_is_valid():
    assert validate_library() == []


def test_every_check_maps_to_iso_and_csf():
    for chk in load_checks():
        assert chk.mappings["iso27001_2022"], chk.id
        assert chk.mappings["nist_csf_2_0"], chk.id
