# AI GRC: automated evidence analysis for ISO 27001, NIST CSF 2.0 and SOC 2

[![CI](https://github.com/Filius-Dei/ai-grc/actions/workflows/ci.yml/badge.svg)](https://github.com/Filius-Dei/ai-grc/actions/workflows/ci.yml)
[![GRC scan](https://github.com/Filius-Dei/ai-grc/actions/workflows/grc-scan.yml/badge.svg)](https://github.com/Filius-Dei/ai-grc/actions/workflows/grc-scan.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

AI GRC automatically **gathers platform evidence** (GitHub, AWS and attested
organizational records), **assesses it against three frameworks at once**, and
produces **charts and a ranked risk register** that tells you what to fix first.

| Framework | Version | Controls in catalog |
|---|---|---|
| ISO/IEC 27001:2022 | 2022 edition, Annex A plus ISMS clauses 4 to 10 | 93 Annex A controls (37 organizational, 8 people, 14 physical, 34 technological) and 23 clauses |
| NIST Cybersecurity Framework 2.0 | NIST CSWP 29 (Feb 2024) | 6 Functions, 22 Categories, 106 Subcategories |
| SOC 2, Type II view | AICPA Trust Services Criteria 2017 (revised points of focus 2022) | 61 criteria (33 common criteria, 3 availability, 2 confidentiality, 5 processing integrity, 18 privacy) |

**See it:**

* 🌐 **Published reports (GitHub Pages):** <https://filius-dei.github.io/AI-GRC/>, with the
  synthetic demo and a live self-assessment of this repository, refreshed weekly. Every
  scan run also attaches the full reports as a downloadable `grc-reports` artifact on the
  [Actions page](https://github.com/Filius-Dei/AI-GRC/actions/workflows/grc-scan.yml).
* 📄 **Demo report in the repository:** [`docs/demo/report.md`](docs/demo/report.md) ·
  [risk register CSV](docs/demo/risk_register.csv) · [full results JSON](docs/demo/results.json)

> **The demo uses synthetic data.** "Acme Analytics" is a fictional organization
> generated to show every feature, including twelve months of history for the SOC 2
> Type II view. It describes no real company.

---

## What the output looks like

All charts below come from the synthetic demo in [`docs/demo`](docs/demo).

### Framework posture

![Compliance score and evidence coverage per framework](docs/demo/charts/framework_scores.png)

Score and coverage are always shown together. **Score** is the share of *assessed*
controls that are met; **coverage** is how much of the framework automated or attested
evidence can see. Controls without evidence are *not assessed*, never assumed compliant.

![Control status by framework](docs/demo/charts/control_status.png)

### Risk register, ranked by what to address first

![Risk register ranked by remediation priority](docs/demo/charts/risk_ranking.png)

![Likelihood and impact heat map](docs/demo/charts/risk_heatmap.png)

Ranking rule: **inherent score** (likelihood × impact) → **framework breadth** (how
many ISO, CSF and SOC 2 controls the gap affects) → **effort** (quick wins first).
Top five in the demo:

| Rank | Risk | Control gap (requirement not met) | Rating | Score | Controls affected | Effort |
|---:|---|---|---|---:|---:|---|
| 1 | R-001 | Account level S3 Block Public Access enabled | Critical | 20 | 7 | Low |
| 2 | R-002 | No open critical or high severity Dependabot alerts | High | 16 | 4 | Medium |
| 3 | R-003 | All IAM users with console access have MFA | High | 16 | 3 | Low |
| 4 | R-004 | At least one AWS Backup plan exists | High | 15 | 3 | Medium |
| 5 | R-005 | All critical vendors reviewed in the last 12 months | High | 12 | 6 | Medium |

The full register (16 risks: 1 critical, 8 high, 7 medium) is in
[`docs/demo/risk_register.csv`](docs/demo/risk_register.csv), with owners, target dates
and the exact ISO, CSF and SOC 2 controls for each risk.

### Framework detail

![ISO 27001 Annex A by theme](docs/demo/charts/iso_themes.png)
![NIST CSF 2.0 by Function](docs/demo/charts/csf_functions.png)
![SOC 2 criteria by series](docs/demo/charts/soc2_series.png)

### SOC 2 Type II: operating effectiveness over a period

![SOC 2 Type II operating effectiveness](docs/demo/charts/soc2_type2.png)
![Posture trend across snapshots](docs/demo/charts/posture_trend.png)

A criterion "operated effectively" only if it was compliant in **every** snapshot of
the period in which it was assessed; every other assessed snapshot is an exception.

---

## How it works

```mermaid
flowchart LR
  subgraph Collect
    GH[GitHub REST API] --> S
    AWS[AWS APIs via boto3] --> S
    AT[Attestations YAML<br/>policies, HR, IR, DR, vendors] --> S
    S[(Evidence snapshot<br/>JSON, timestamped)]
  end
  S --> H[(Evidence history<br/>evidence branch)]
  H --> E[Check engine<br/>51 checks]
  E --> X{Crosswalk}
  X --> ISO[ISO/IEC 27001:2022]
  X --> CSF[NIST CSF 2.0]
  X --> SOC[SOC 2 TSC]
  E --> R[Risk register<br/>score, breadth, effort]
  H --> T2[SOC 2 Type II<br/>period view]
  ISO & CSF & SOC & R & T2 --> AI[Claude narrative<br/>or deterministic summary]
  AI --> OUT[HTML report, charts,<br/>CSV, JSON, Markdown]
```

1. **Collect.** Read only collectors produce a timestamped evidence snapshot. If a value
   cannot be read (for example a setting that needs admin rights) it is recorded as
   *not collected*. The tool never guesses.
2. **Check.** 51 evidence checks ([`checks.yaml`](grc_ai/data/checks.yaml)) evaluate
   the snapshot: 16 GitHub, 13 AWS and 22 attestation checks.
3. **Map.** Each check maps to the controls it evidences in all three frameworks
   ([crosswalk](docs/CROSSWALK.md)). One failed check shows up everywhere it matters.
4. **Score and rank.** Controls roll up to compliant, partial, non compliant or not
   assessed; failed checks become ranked risks.
5. **Explain.** With an Anthropic API key, Claude writes the executive summary and
   remediation priorities from the aggregated results (never raw evidence). Without
   one, a deterministic summary is produced from the same numbers.

Full details: [docs/METHODOLOGY.md](docs/METHODOLOGY.md).

## Quick start

```bash
git clone https://github.com/Filius-Dei/ai-grc.git
cd ai-grc
pip install -e ".[dev]"
```

Build the synthetic demo report:

```bash
ai-grc demo --out site/demo
```

Assess your own GitHub repository (needs a token that can read the repository; add
`security-events: read` for alert counts):

```bash
export GITHUB_TOKEN=<token>
ai-grc collect --github your-org/your-repo --org "Your Org" --attestations examples/attestations.example.yaml
ai-grc report --history evidence/snapshots --out site/live
```

Add AWS evidence (read only, for example the `SecurityAudit` managed policy):

```bash
pip install -e ".[aws]"
ai-grc collect --aws --aws-region us-east-1 --github your-org/your-repo --attestations my-attestations.yaml
```

Enable the AI narrative:

```bash
pip install -e ".[ai]"
export ANTHROPIC_API_KEY=<key>
ai-grc report --history evidence/snapshots --out site/live
```

Other commands: `ai-grc validate` (checks catalogs and mappings), `ai-grc crosswalk`
(regenerates [docs/CROSSWALK.md](docs/CROSSWALK.md)), `ai-grc site` (landing page).

Each run of `collect` adds one snapshot, and the SOC 2 Type II period view uses all
snapshots in the history directory.

### Continuous, automatic collection with GitHub Actions

[`.github/workflows/grc-scan.yml`](.github/workflows/grc-scan.yml) runs weekly and on
demand. It:

1. restores the snapshot history from the `evidence` branch,
2. collects live evidence from this repository with the workflow's `GITHUB_TOKEN`,
3. builds the live report and the demo, and publishes both to GitHub Pages,
4. attaches the reports to the run as the `grc-reports` artifact,
5. commits the new snapshot to the `evidence` branch (keeping the latest 104).

Add an `ANTHROPIC_API_KEY` repository secret to enable the Claude narrative. To publish
to GitHub Pages, set **Settings → Pages → Build and deployment → Source** to
**GitHub Actions**; until then the workflow skips the Pages steps and still produces the
artifact and the evidence history.

## Evidence checks at a glance

| Source | Checks | Examples |
|---|---:|---|
| GitHub | 16 | protected default branch, required reviews, force push blocked, status checks, SECURITY.md, CODEOWNERS, Dependabot config and open alerts, code scanning, secret scanning, least privilege workflow tokens, SHA pinned Actions, signed commits, license, organization 2FA |
| AWS | 13 | root MFA, no root keys, IAM user MFA, password length of 14 or more, key age of 90 days or less, multi region CloudTrail, log validation, GuardDuty, S3 Block Public Access, EBS default encryption, AWS Config, Security Hub, AWS Backup |
| Attestations | 22 | policy approval, training completion, background screening, risk assessment, IR tabletop, DR test, access reviews, leaver access, vendor reviews, asset inventory, classification, internal audit, management review, penetration test, cloud provider reports, privacy notice, TLS standard, security owner, threat intelligence, endpoint protection, capacity monitoring, incident records |

## Accuracy and verification

Every control identifier was checked three ways:

1. **Structure tests** ([`tests/test_catalogs.py`](tests/test_catalogs.py)) assert the
   published shape of each framework: 93 Annex A controls split 37/8/14/34, 23 ISMS
   clauses, 106 CSF subcategories across 22 categories (including the numbering gaps such
   as ID.AM-06 that exist in CSF 2.0), and 61 SOC 2 criteria with the correct count per
   series.
2. **Independent cross-check** ([`scripts/verify_catalogs.py`](scripts/verify_catalogs.py),
   run in CI) compares every identifier with the CISO Assistant framework library, and
   the CSF 2.0 subcategory text word for word (106 of 106 identical).
3. **Mapping validation** (`ai-grc validate`, run in CI) rejects any check that maps to
   a control that does not exist. Each CSF mapping was also reviewed against the
   official subcategory text.

The test suite (40 tests) also covers every check operator, control roll up, the
score arithmetic, the risk ranking order, the Type II exception logic, the GitHub
collector's refusal to guess unreadable settings, and an end to end demo build.

## Limitations

* **Not an audit.** ISO/IEC 27001 certification needs an accredited certification
  body. A SOC 2 Type II report can only be issued by a licensed CPA firm. This tool
  helps you prepare and monitor continuously.
* **Partial coverage by design.** Automated evidence sees mostly technical controls.
  In the demo, 55% of ISO Annex A, 42% of CSF 2.0 and 49% of SOC 2 criteria are
  assessed; the rest need documents, records or interviews.
* **The crosswalk is this project's interpretation**, not an official mapping from
  ISO, NIST or the AICPA. See [SOURCES.md](SOURCES.md) for authoritative mapping sources.
* **Likelihood and impact are defaults.** Calibrate them to your own risk appetite.

## Sources, similar projects and acknowledgements

* [SOURCES.md](SOURCES.md): catalog of frameworks, references, the independent
  verification source, and 18 similar open source GRC and evidence collection projects
  on GitHub (Prowler, CISO Assistant, Auditree, Comply, Probo, Comp AI, OpenSSF
  Scorecard, the GRC Engineering Club's Claude GRC toolkit, OSCAL and more), with what
  each does and how it relates.
* [ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md): the standards bodies and projects this
  work builds on.
* [docs/METHODOLOGY.md](docs/METHODOLOGY.md) and [docs/CROSSWALK.md](docs/CROSSWALK.md).

## Contributing and security

See [CONTRIBUTING.md](CONTRIBUTING.md). Report vulnerabilities privately as described
in [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE). Framework identifiers belong to their publishers: NIST CSF text is a
U.S. Government work; ISO/IEC and AICPA text is not reproduced.
