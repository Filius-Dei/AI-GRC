# Methodology

This document explains exactly how evidence becomes scores, how risks are rated and
ranked, and what the results can and cannot be used for.

## 1. Evidence collection

Evidence is gathered into a **snapshot**: one JSON document with a timestamp, the
subject (repository, cloud account), a flat dictionary of evidence values and a
dictionary of anything that could not be collected (with the reason).

| Source | How | Examples |
|---|---|---|
| GitHub | REST API with a repository token | branch rulesets, required reviews, SECURITY.md, Dependabot and code scanning alerts, workflow token permissions, Action pinning, commit signatures |
| AWS | boto3, read only (for example the `SecurityAudit` managed policy) | root MFA and keys, IAM MFA and key age, CloudTrail, GuardDuty, S3 Block Public Access, EBS default encryption, AWS Config, Security Hub, AWS Backup |
| Attestations | a YAML file kept under change control | policy approval dates, training completion, access reviews, vendor reviews, incident and DR test records |

A collector **never guesses**. If an API is not readable with the credentials in use
(for example classic branch protection, which needs admin rights) the value is left
out and the check reports `not_collected`. Missing evidence is never treated as a
pass or as a fail.

## 2. Checks

Each check in [`grc_ai/data/checks.yaml`](../grc_ai/data/checks.yaml) compares one
evidence value with an expectation using one of six operators: `is_true`,
`is_false`, `eq`, `gte`, `lte` and `age_days_lte` (a date no older than N days
relative to the snapshot date; future dates are invalid). A value of the wrong type
is a failure, never a pass.

Each check also carries:

* **likelihood** and **impact** (1 to 5) used if the check fails,
* **effort** to remediate (1 low, 2 medium, 3 high),
* the **controls** it provides evidence for in each framework.

## 3. Crosswalk

The mapping from checks to controls is this project's own good-faith interpretation,
reviewed against the official text of each control:

* NIST CSF 2.0 subcategory text is reproduced from NIST CSWP 29 and every mapping was
  read against it. For example, ATT-06 (disaster recovery test) maps to PR.DS-11
  because that subcategory states that backups are *tested*, and it deliberately does
  **not** map to RC.RP-01, which describes executing recovery during a real incident.
* ISO/IEC 27001:2022 mappings use Annex A control titles and ISMS clause titles.
* SOC 2 mappings use the AICPA 2017 Trust Services Criteria (revised points of focus 2022).

The full table is in [CROSSWALK.md](CROSSWALK.md). It is not an official crosswalk
from ISO, NIST or the AICPA. For authoritative mappings see NIST's OLIR program and
the AICPA's published mappings (listed in [SOURCES.md](../SOURCES.md)).

## 4. Control status

For every control, the results of all mapped checks that were collected are combined:

| Status | Rule |
|---|---|
| Compliant | every collected mapped check passed |
| Partial | some passed, some failed |
| Non compliant | every collected mapped check failed |
| Not assessed | no mapped check, or none of them was collected |

**Score** = (compliant + 0.5 × partial) ÷ assessed controls.
**Coverage** = assessed controls ÷ all controls in the framework.

Both numbers are always shown together. A high score with low coverage means "what
we can see automatically looks good", not "the framework is satisfied". ISO/IEC
27001 ISMS clauses 4 to 10 are reported separately from the 93 Annex A controls.

## 5. Risk register

Every failed check becomes a risk.

* **Inherent score** = likelihood × impact (1 to 25).
* **Rating bands**: Critical 20 to 25, High 10 to 16, Medium 5 to 9, Low 1 to 4.
  (On a 5 × 5 matrix the possible products are 1, 2, 3, 4, 5, 6, 8, 9, 10, 12, 15,
  16, 20 and 25, so every product falls in exactly one band.)
* **Target remediation**: Critical 30 days, High 60, Medium 90, Low 180.
* **Owner** defaults by source: Engineering (GitHub), Cloud Platform (AWS),
  GRC / Security (attestations).

### Ranking: which risk to address first

Risks are sorted by:

1. **Inherent score**, highest first.
2. **Framework breadth**, highest first: the number of distinct controls the failing
   check maps to across all three frameworks. Among equally severe risks, the fix that
   closes the most control gaps buys the most assurance.
3. **Effort**, lowest first, so quick wins come before projects of equal value.
4. Check identifier, for a stable order.

Checks that could not be collected are listed separately as **evidence gaps**. They
are unknowns, not risks, and are never ranked as if they had failed.

## 6. SOC 2 Type II period view

A SOC 2 Type II examination tests whether controls **operated effectively over a
period** (commonly 3 to 12 months), not just whether they exist on one day. The tool
approximates this from its snapshot history:

* every snapshot is evaluated independently;
* a criterion **operated effectively** only if it was compliant in every snapshot in
  which it was assessed;
* each assessed but non compliant snapshot counts as an **exception**;
* a criterion never assessed is never reported as effective.

The scheduled workflow stores one snapshot per run on the `evidence` branch, so the
period view grows automatically. The demo uses twelve monthly synthetic snapshots
that include remediations (failures that stop) and regressions (failures that return).

## 7. AI narrative

If an Anthropic credential is available, Claude writes the executive summary,
priorities and evidence gap guidance from the **aggregated** results (scores, risk
titles, ratings, control identifiers). Raw evidence, tokens and credentials are never
sent. The prompt requires the model to use only facts present in the data. Without a
credential, or if the request fails or is declined, a deterministic summary built
from the same numbers is used instead. The report always states which engine wrote
the narrative.

## 8. Limitations

* This is a readiness tool. ISO/IEC 27001 certification requires an accredited
  certification body; a SOC 2 report can only be issued by a licensed CPA firm.
* Automated evidence covers mainly technical controls. Physical, people and many
  governance controls require documents, records, observation and interviews.
* Attestations are only as reliable as the records behind them; keep an
  `evidence_ref` for every value.
* Likelihood and impact defaults are generic. Calibrate them to your own threat
  model and risk appetite in `checks.yaml`.
