"""GitHub evidence collector (REST API).

Uses endpoints that a repository scoped token can read (for example the GITHUB_TOKEN
in Actions with `contents: read`, `security-events: read`). When an endpoint is not
readable with the token in use, the related evidence is left out and recorded as an
error, so the check reports "not_collected" instead of a false pass or fail.
"""

from __future__ import annotations

import base64
import os
import re
from typing import Any

import requests
import yaml

API = os.environ.get("GITHUB_API_URL", "https://api.github.com")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
USES_RE = re.compile(r"^\s*-?\s*uses:\s*['\"]?([^\s'\"#]+)", re.MULTILINE)


class GitHubCollector:
    name = "github"

    def __init__(self, repo: str, token: str | None = None, session: requests.Session | None = None):
        if "/" not in repo:
            raise ValueError("repo must look like owner/name")
        self.repo = repo
        self.owner = repo.split("/", 1)[0]
        self.token = token or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        self.http = session or requests.Session()
        self.http.headers.update({"Accept": "application/vnd.github+json",
                                  "X-GitHub-Api-Version": "2022-11-28",
                                  "User-Agent": "ai-grc-evidence-analyzer"})
        if self.token:
            self.http.headers["Authorization"] = f"Bearer {self.token}"
        self.evidence: dict[str, Any] = {}
        self.errors: dict[str, str] = {}

    # ------------------------------------------------------------------ http
    def _get(self, path: str, **params) -> requests.Response:
        return self.http.get(f"{API}{path}", params=params or None, timeout=30)

    def _json(self, path: str, **params) -> Any:
        r = self._get(path, **params)
        r.raise_for_status()
        return r.json()

    def _paged(self, path: str, limit: int = 1000, **params) -> list:
        items, page = [], 1
        while len(items) < limit:
            r = self._get(path, per_page=100, page=page, **params)
            r.raise_for_status()
            batch = r.json()
            items.extend(batch)
            if len(batch) < 100:
                break
            page += 1
        return items

    def _file_exists(self, *paths: str) -> bool:
        for p in paths:
            if self._get(f"/repos/{self.repo}/contents/{p}").status_code == 200:
                return True
        return False

    def _record(self, keys: list[str], exc: Exception) -> None:
        msg = str(exc)
        if isinstance(exc, requests.HTTPError) and exc.response is not None:
            msg = f"HTTP {exc.response.status_code}: {exc.response.json().get('message', '') if exc.response.content else ''}"
        for k in keys:
            self.errors[k] = msg

    # ------------------------------------------------------------- collect
    def collect(self) -> dict[str, Any]:
        repo = self._json(f"/repos/{self.repo}")
        branch = repo["default_branch"]
        self.evidence["github.repo.full_name"] = repo["full_name"]
        self.evidence["github.repo.visibility"] = repo.get("visibility")
        self.evidence["github.files.license"] = repo.get("license") is not None

        self._branch(branch)
        self._files()
        self._security_features(repo)
        self._dependabot()
        self._code_scanning()
        self._workflows()
        self._commits()
        self._org(repo)
        return {"evidence": self.evidence, "errors": self.errors,
                "subject": {"github_repo": self.repo, "default_branch": branch}}

    def _branch(self, branch: str) -> None:
        keys = ["github.default_branch.protected", "github.default_branch.required_approvals",
                "github.default_branch.force_push_blocked", "github.default_branch.required_status_checks"]
        try:
            protected = bool(self._json(f"/repos/{self.repo}/branches/{branch}").get("protected"))
        except Exception as exc:  # noqa: BLE001
            self._record(keys, exc)
            return
        self.evidence["github.default_branch.protected"] = protected
        # Values found in rulesets (readable by anyone with read access).
        approvals, force_blocked, status_checks = 0, False, False
        try:
            rules = self._json(f"/repos/{self.repo}/rules/branches/{branch}")
            types = {r.get("type"): r for r in rules}
            if "pull_request" in types:
                approvals = int(types["pull_request"].get("parameters", {}).get("required_approving_review_count", 0))
            force_blocked = "non_fast_forward" in types
            status_checks = "required_status_checks" in types
        except Exception as exc:  # noqa: BLE001
            self.errors["github.rulesets"] = str(exc)
        # Classic branch protection (reading it needs admin rights on the repository).
        classic_known = False
        r = self._get(f"/repos/{self.repo}/branches/{branch}/protection")
        if r.status_code == 200:
            classic_known = True
            p = r.json()
            reviews = p.get("required_pull_request_reviews")
            if reviews:
                approvals = max(approvals, int(reviews.get("required_approving_review_count", 0)))
            force_blocked = force_blocked or not p.get("allow_force_pushes", {}).get("enabled", False)
            status_checks = status_checks or bool(p.get("required_status_checks"))
        elif r.status_code == 404 and "not protected" in r.text.lower():
            classic_known = True  # GitHub answers "Branch not protected": no classic protection configured
        # A setting is definitive when it is satisfied, when no protection exists at all,
        # or when classic protection could be read. Otherwise classic protection may still
        # enforce it, so report it as not collected rather than guessing.
        definitive = not protected or classic_known
        for key, value, satisfied in (
            ("github.default_branch.required_approvals", approvals, approvals >= 1),
            ("github.default_branch.force_push_blocked", force_blocked, force_blocked),
            ("github.default_branch.required_status_checks", status_checks, status_checks),
        ):
            if satisfied or definitive:
                self.evidence[key] = value
            else:
                self.errors[key] = "classic branch protection is not readable with this token (needs admin)"

    def _files(self) -> None:
        self.evidence["github.files.security_policy"] = self._file_exists(
            "SECURITY.md", ".github/SECURITY.md", "docs/SECURITY.md")
        self.evidence["github.files.codeowners"] = self._file_exists(
            "CODEOWNERS", ".github/CODEOWNERS", "docs/CODEOWNERS")
        self.evidence["github.files.dependabot_config"] = self._file_exists(
            ".github/dependabot.yml", ".github/dependabot.yaml", "renovate.json", ".github/renovate.json")

    def _security_features(self, repo: dict) -> None:
        sa = repo.get("security_and_analysis") or {}
        status = (sa.get("secret_scanning") or {}).get("status")
        if status in ("enabled", "disabled"):
            self.evidence["github.secret_scanning.enabled"] = status == "enabled"
        else:
            self.errors["github.secret_scanning.enabled"] = "security_and_analysis not visible to this token"

    def _dependabot(self) -> None:
        key = "github.dependabot.open_critical_high"
        try:
            alerts = self._paged(f"/repos/{self.repo}/dependabot/alerts", state="open", severity="critical,high")
            self.evidence[key] = len(alerts)
        except Exception as exc:  # noqa: BLE001
            self._record([key], exc)

    def _code_scanning(self) -> None:
        r = self._get(f"/repos/{self.repo}/code-scanning/alerts", state="open", per_page=100)
        if r.status_code == 200:
            alerts = self._paged(f"/repos/{self.repo}/code-scanning/alerts", state="open")
            self.evidence["github.code_scanning.enabled"] = True
            self.evidence["github.code_scanning.open_critical_high"] = sum(
                (a.get("rule") or {}).get("security_severity_level") in ("critical", "high") for a in alerts)
        elif r.status_code == 404:
            # 404 means no code scanning analysis exists for the repository.
            self.evidence["github.code_scanning.enabled"] = False
            self.errors["github.code_scanning.open_critical_high"] = "code scanning not enabled"
        else:
            msg = f"HTTP {r.status_code}"
            self.errors["github.code_scanning.enabled"] = msg
            self.errors["github.code_scanning.open_critical_high"] = msg

    def _workflows(self) -> None:
        keys = ["github.workflows.missing_permissions", "github.workflows.unpinned_actions"]
        r = self._get(f"/repos/{self.repo}/contents/.github/workflows")
        if r.status_code == 404:
            self.evidence["github.workflows.count"] = 0
            self.evidence[keys[0]] = 0
            self.evidence[keys[1]] = 0
            return
        try:
            r.raise_for_status()
            files = [f for f in r.json() if f["name"].endswith((".yml", ".yaml"))]
            missing = unpinned = 0
            for f in files:
                body = base64.b64decode(self._json(f["url"].replace(API, ""))["content"]).decode("utf-8", "replace")
                m, u = analyze_workflow(body)
                missing += m
                unpinned += u
            self.evidence["github.workflows.count"] = len(files)
            self.evidence[keys[0]] = missing
            self.evidence[keys[1]] = unpinned
        except Exception as exc:  # noqa: BLE001
            self._record(keys, exc)

    def _commits(self) -> None:
        key = "github.commits.signed_ratio"
        try:
            commits = self._json(f"/repos/{self.repo}/commits", per_page=50)
            if commits:
                verified = sum(bool(c["commit"].get("verification", {}).get("verified")) for c in commits)
                self.evidence[key] = round(verified / len(commits), 3)
                self.evidence["github.commits.sampled"] = len(commits)
        except Exception as exc:  # noqa: BLE001
            self._record([key], exc)

    def _org(self, repo: dict) -> None:
        key = "github.org.two_factor_required"
        if repo.get("owner", {}).get("type") != "Organization":
            self.errors[key] = "repository is owned by a personal account; organization 2FA policy not applicable"
            return
        try:
            value = self._json(f"/orgs/{self.owner}").get("two_factor_requirement_enabled")
            if value is None:
                self.errors[key] = "two_factor_requirement_enabled is only visible to organization owners"
            else:
                self.evidence[key] = bool(value)
        except Exception as exc:  # noqa: BLE001
            self._record([key], exc)


def analyze_workflow(text: str) -> tuple[int, int]:
    """Return (missing_top_level_permissions, unpinned_action_refs) for one workflow file."""
    try:
        doc = yaml.safe_load(text) or {}
    except yaml.YAMLError:
        doc = {}
    missing = 0 if isinstance(doc, dict) and "permissions" in doc else 1
    unpinned = 0
    for ref in USES_RE.findall(text):
        if ref.startswith("./") or ref.startswith("docker://"):
            continue
        version = ref.rsplit("@", 1)[1] if "@" in ref else ""
        if not SHA_RE.match(version):
            unpinned += 1
    return missing, unpinned
