import json
from pathlib import Path

import requests

from grc_ai.catalogs import load_checks
from grc_ai.collectors import build_snapshot, load_attestations
from grc_ai.collectors.github import API, GitHubCollector, analyze_workflow
from grc_ai.engine import evaluate_snapshot

ROOT = Path(__file__).resolve().parents[1]


def test_analyze_workflow():
    wf = """
name: ci
on: [push]
permissions:
  contents: read
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@0ad4b8fadaa221de15dcec353f45205ec38ea70b
      - uses: actions/setup-python@v5
      - uses: ./local-action
      - name: x
        uses: docker://alpine:3.20
"""
    assert analyze_workflow(wf) == (0, 1)
    assert analyze_workflow("on: push\njobs: {}\n") == (1, 0)


class FakeResponse:
    def __init__(self, status, body):
        self.status_code = status
        self._body = body
        self.text = json.dumps(body)
        self.content = self.text.encode()

    def json(self):
        return self._body

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(response=self)


class FakeSession(requests.Session):
    def __init__(self, routes):
        super().__init__()
        self.routes = routes

    def get(self, url, params=None, timeout=None):  # noqa: ARG002
        path = url.replace(API, "")
        return FakeResponse(*self.routes.get(path, (404, {"message": "Not Found"})))


def _routes(protected, rules, classic):
    r = "/repos/o/r"
    return {
        r: (200, {"full_name": "o/r", "default_branch": "main", "visibility": "public", "license": {"key": "mit"},
                  "owner": {"type": "User"}}),
        f"{r}/branches/main": (200, {"protected": protected}),
        f"{r}/rules/branches/main": (200, rules),
        f"{r}/branches/main/protection": classic,
        f"{r}/contents/SECURITY.md": (200, {}),
        f"{r}/dependabot/alerts": (200, []),
        f"{r}/commits": (200, [{"commit": {"verification": {"verified": True}}},
                               {"commit": {"verification": {"verified": False}}}]),
    }


def test_github_unprotected_branch_is_definitive():
    s = FakeSession(_routes(False, [], (404, {"message": "Branch not protected"})))
    out = GitHubCollector("o/r", token="t", session=s).collect()
    ev = out["evidence"]
    assert ev["github.default_branch.protected"] is False
    assert ev["github.default_branch.required_approvals"] == 0
    assert ev["github.default_branch.force_push_blocked"] is False
    assert ev["github.files.security_policy"] is True
    assert ev["github.files.codeowners"] is False
    assert ev["github.dependabot.open_critical_high"] == 0
    assert ev["github.commits.signed_ratio"] == 0.5
    assert ev["github.code_scanning.enabled"] is False
    assert "github.org.two_factor_required" in out["errors"]  # personal account: not applicable


def test_github_protected_but_unreadable_is_not_guessed():
    s = FakeSession(_routes(True, [], (403, {"message": "Resource not accessible by integration"})))
    out = GitHubCollector("o/r", token="t", session=s).collect()
    for key in ("required_approvals", "force_push_blocked", "required_status_checks"):
        assert f"github.default_branch.{key}" not in out["evidence"]
        assert f"github.default_branch.{key}" in out["errors"]


def test_github_rulesets_are_read():
    rules = [{"type": "pull_request", "parameters": {"required_approving_review_count": 2}},
             {"type": "non_fast_forward"}]
    s = FakeSession(_routes(True, rules, (403, {"message": "no"})))
    ev = GitHubCollector("o/r", token="t", session=s).collect()["evidence"]
    assert ev["github.default_branch.required_approvals"] == 2
    assert ev["github.default_branch.force_push_blocked"] is True
    assert "github.default_branch.required_status_checks" not in ev  # unknown: classic may still require it


def test_example_attestations_cover_every_attestation_check():
    part = load_attestations(ROOT / "examples" / "attestations.example.yaml")
    snap = build_snapshot([part], "test", synthetic=True)
    snap["collected_at"] = "2026-11-29T00:00:00+00:00"
    attest = [c for c in load_checks() if c.source == "attestation"]
    results = {r.check_id: r for r in evaluate_snapshot(attest, snap)}
    assert all(r.status != "not_collected" for r in results.values()), [
        k for k, r in results.items() if r.status == "not_collected"]
    assert part["evidence"]["attest.policy.infosec_policy_approved"] == "2026-03-14"
