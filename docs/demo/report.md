# GRC assessment: Acme Analytics (fictional demo organization)

> **Synthetic demo data.** This report is generated from a fictional organization to demonstrate the tool. It describes no real company.

As of **2026-11-29** from 12 evidence snapshot(s). Narrative engine: `deterministic`.

| Framework | Score | Assessed | Coverage | Compliant | Partial | Non compliant | Not assessed |
|---|---:|---:|---:|---:|---:|---:|---:|
| ISO/IEC 27001:2022 | 64% | 51/93 | 55% | 27 | 11 | 13 | 42 |
| NIST CSF 2.0 | 69% | 44/106 | 42% | 25 | 11 | 8 | 62 |
| SOC 2 (TSC 2017) | 58% | 30/61 | 49% | 12 | 11 | 7 | 31 |

## Executive summary

Automated assessment results: ISO/IEC 27001:2022 64% of assessed controls met (51/93 assessed, 55% coverage); NIST CSF 2.0 69% of assessed controls met (44/106 assessed, 42% coverage); SOC 2 (TSC 2017) 58% of assessed controls met (30/61 assessed, 49% coverage).
The risk register holds 16 open risks (1 critical, 8 high, 7 medium).
The first priority is R-001: Account level S3 Block Public Access enabled (score 20, Critical).
Controls without automated evidence are reported as not assessed and need manual evidence; this report does not replace an ISO/IEC 27001 certification audit or a SOC 2 examination by a licensed CPA firm.

## Top priorities

1. **R-001 Account level S3 Block Public Access enabled** (Critical, score 20, affects 7 controls, effort low). First step: Turn on all four account level S3 Block Public Access settings.
2. **R-002 No open critical or high severity Dependabot alerts** (High, score 16, affects 4 controls, effort medium). First step: Upgrade or patch the affected packages; document risk acceptance for any exception.
3. **R-003 All IAM users with console access have MFA** (High, score 16, affects 3 controls, effort low). First step: Enforce MFA for every console user, or move users to IAM Identity Center with MFA.
4. **R-004 At least one AWS Backup plan exists** (High, score 15, affects 3 controls, effort medium). First step: Create AWS Backup plans covering production data stores, with cross account copies.
5. **R-005 All critical vendors reviewed in the last 12 months** (High, score 12, affects 6 controls, effort medium). First step: Obtain SOC 2 or ISO 27001 reports or questionnaires for each critical vendor and track exceptions.

## Framework observations

**ISO/IEC 27001:2022:** 27 compliant, 11 partial, 13 non compliant and 42 not assessed of 93 controls.

**NIST CSF 2.0:** 25 compliant, 11 partial, 8 non compliant and 62 not assessed of 106 controls.

**SOC 2 (TSC 2017):** 12 compliant, 11 partial, 7 non compliant and 31 not assessed of 61 controls.

**SOC 2 Type II period view (2025-12-28 to 2026-11-29, 12 snapshots):** 9 criteria operated without exceptions; 21 had at least one exception.

## Evidence gaps

- ATT-19 Threat intelligence sources monitored: evidence not collected
- ATT-21 Capacity and availability monitoring with alerting in place: evidence not collected

## Risk register (ranked)

| Rank | ID | Control gap (requirement not met) | Rating | Score (L x I) | Controls | Effort | Owner | Target |
|---:|---|---|---|---:|---:|---|---|---|
| 1 | R-001 | Account level S3 Block Public Access enabled | Critical | 20 (4 x 5) | 7 | Low | Cloud Platform | 30 days |
| 2 | R-002 | No open critical or high severity Dependabot alerts | High | 16 (4 x 4) | 4 | Medium | Engineering | 60 days |
| 3 | R-003 | All IAM users with console access have MFA | High | 16 (4 x 4) | 3 | Low | Cloud Platform | 60 days |
| 4 | R-004 | At least one AWS Backup plan exists | High | 15 (3 x 5) | 3 | Medium | Cloud Platform | 60 days |
| 5 | R-005 | All critical vendors reviewed in the last 12 months | High | 12 (3 x 4) | 6 | Medium | GRC / Security | 60 days |
| 6 | R-006 | Endpoints with disk encryption and EDR (95% or more) | High | 12 (3 x 4) | 6 | Medium | GRC / Security | 60 days |
| 7 | R-007 | Third party Actions pinned to a full commit SHA | High | 12 (3 x 4) | 5 | Low | Engineering | 60 days |
| 8 | R-008 | No open critical or high severity code scanning alerts | High | 12 (3 x 4) | 5 | Medium | Engineering | 60 days |
| 9 | R-009 | Business continuity and disaster recovery test in the last 12 months | High | 10 (2 x 5) | 9 | Medium | GRC / Security | 60 days |
| 10 | R-010 | Security awareness training completed by 95% or more of staff | Medium | 9 (3 x 3) | 6 | Low | GRC / Security | 90 days |
| 11 | R-011 | No active access keys older than 90 days | Medium | 9 (3 x 3) | 5 | Low | Cloud Platform | 90 days |
| 12 | R-012 | Workflows declare least privilege token permissions | Medium | 9 (3 x 3) | 4 | Low | Engineering | 90 days |
| 13 | R-013 | Internal audit or independent review in the last 12 months | Medium | 6 (2 x 3) | 5 | Medium | GRC / Security | 90 days |
| 14 | R-014 | CloudTrail log file validation enabled | Medium | 6 (2 x 3) | 4 | Low | Cloud Platform | 90 days |
| 15 | R-015 | Recent commits are cryptographically signed (80% or more) | Medium | 6 (2 x 3) | 4 | Medium | Engineering | 90 days |
| 16 | R-016 | IAM password policy requires 14 or more characters | Medium | 6 (2 x 3) | 3 | Low | Cloud Platform | 90 days |
