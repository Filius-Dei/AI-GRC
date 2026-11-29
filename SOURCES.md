# Sources and references

Catalog of the standards, references and similar open source projects used to build
and verify this project.

* Every GitHub project listed in section 4 was confirmed to exist through the GitHub
  API on **2026-11-29**; star counts are a snapshot from that date and will change.
* Publisher links (ISO, NIST, AICPA, CIS, AWS, CISA) are the canonical pages for each
  document. They are checked automatically by the `links` job in CI
  ([`scripts/check_links.py`](scripts/check_links.py)). On 2026-11-29 every link
  returned HTTP 200 except iso.org and cisa.gov, which block automated requests (HTTP
  403) and were left as the canonical publisher URLs.

## 1. Frameworks

| Framework | Publisher | Version used | Reference | How it is used here |
|---|---|---|---|---|
| ISO/IEC 27001:2022 Information security, cybersecurity and privacy protection: Information security management systems: Requirements | ISO/IEC JTC 1/SC 27 | 2022 edition (with Amd 1:2024) | <https://www.iso.org/standard/82875.html> | Annex A control identifiers and titles (93 controls in 4 themes) and ISMS clause titles 4 to 10. The standard's text is copyrighted and is not reproduced. |
| ISO/IEC 27002:2022 Information security controls | ISO/IEC JTC 1/SC 27 | 2022 | <https://www.iso.org/standard/75652.html> | Guidance behind the Annex A controls (consulted, not reproduced). |
| NIST Cybersecurity Framework (CSF) 2.0, NIST CSWP 29 | National Institute of Standards and Technology | 2.0, 26 Feb 2024 | <https://doi.org/10.6028/NIST.CSWP.29> · <https://www.nist.gov/cyberframework> | 6 Functions, 22 Categories, 106 Subcategories with official text (U.S. Government work). |
| 2017 Trust Services Criteria for Security, Availability, Processing Integrity, Confidentiality, and Privacy (with Revised Points of Focus, 2022) | AICPA | TSC 2017, rev. 2022 | <https://www.aicpa-cima.com/resources/download/2017-trust-services-criteria-with-revised-points-of-focus-2022> | 61 criteria identifiers (CC1.1 to P8.1). Summaries are paraphrased; the official text is copyrighted. |
| SOC 2 examinations (Type I and Type II) | AICPA | n/a | <https://www.aicpa-cima.com/topic/audit-assurance/audit-and-assurance-greater-than-soc-2> | Basis for the Type II operating effectiveness view. |

## 2. Mapping and benchmark references

| Reference | Link | Use |
|---|---|---|
| NIST National Online Informative References (OLIR) program | <https://csrc.nist.gov/projects/olir> | Authoritative informative references between CSF 2.0 and other documents, including ISO/IEC 27001:2022. Recommended for anyone who needs an official crosswalk. |
| NIST CSF 2.0 Reference Tool | <https://csrc.nist.gov/Projects/Cybersecurity-Framework/Filters> | Browsing CSF 2.0 subcategories and implementation examples. |
| CIS Amazon Web Services Foundations Benchmark | <https://www.cisecurity.org/benchmark/amazon_web_services> | Thresholds for AWS checks (password length of 14 or more, access key rotation within 90 days, root MFA, CloudTrail, S3 Block Public Access). |
| OpenSSF Scorecard checks | <https://github.com/ossf/scorecard/blob/main/docs/checks.md> | Inspiration for the GitHub supply chain checks (token permissions, pinned dependencies, branch protection, signed commits, SAST, security policy). |
| GitHub REST API documentation | <https://docs.github.com/en/rest> | Endpoints for rulesets, branch protection, Dependabot alerts, code scanning alerts, repository contents and commits. |
| AWS SecurityAudit managed policy | <https://docs.aws.amazon.com/aws-managed-policy/latest/reference/SecurityAudit.html> | Recommended read only permissions for the AWS collector. |
| CISA Known Exploited Vulnerabilities catalog | <https://www.cisa.gov/known-exploited-vulnerabilities-catalog> | Suggested threat intelligence source (check ATT-19). |

## 3. Independent verification source

| Source | Link | Use |
|---|---|---|
| CISO Assistant framework library (intuitem) | <https://github.com/intuitem/ciso-assistant-community/tree/main/backend/library/libraries> | Machine readable libraries `iso27001-2022.yaml`, `nist-csf-2.0.yaml` and `soc2_2017_with_rev_2022.yaml` are downloaded by [`scripts/verify_catalogs.py`](scripts/verify_catalogs.py) to cross-check every control identifier in this project (and the full CSF 2.0 subcategory text). This check runs in CI. |

## 4. Similar open source projects (GRC, evidence collection, compliance automation)

These projects collect compliance evidence, run control checks, or manage GRC
programs. Each was verified to exist on GitHub on 2026-11-29. Descriptions are
summarized from each project's own repository description.

### Evidence collection and control checks as code

| Project | Stars | Language | What it does | Relation to this project |
|---|---:|---|---|---|
| [prowler-cloud/prowler](https://github.com/prowler-cloud/prowler) | 15,347 | Python | Open source cloud security platform; automated security and compliance checks across AWS, Azure, GCP and more, with compliance framework reports. | Much broader cloud check coverage; its output could feed this tool's AWS evidence. |
| [nccgroup/ScoutSuite](https://github.com/nccgroup/ScoutSuite) | 7,890 | Python | Multi-cloud security auditing tool. | Cloud configuration evidence source. |
| [cloud-custodian/cloud-custodian](https://github.com/cloud-custodian/cloud-custodian) | 6,120 | Python | Rules engine for cloud security, cost optimization and governance using a YAML policy DSL. | Policy as code; can enforce the AWS checks this tool reports on. |
| [ossf/scorecard](https://github.com/ossf/scorecard) | 5,881 | Go | Security health metrics for open source repositories. | Model for the GitHub supply chain checks. |
| [cisagov/ScubaGear](https://github.com/cisagov/ScubaGear) | 2,816 | PowerShell | Assesses Microsoft 365 tenants against CISA's secure configuration baselines. | Candidate evidence source for Microsoft 365. |
| [turbot/steampipe-mod-aws-compliance](https://github.com/turbot/steampipe-mod-aws-compliance) | 417 | SQL (Powerpipe) | Runs CIS, PCI, NIST, HIPAA and other benchmarks across AWS accounts with Powerpipe and Steampipe. | SQL based alternative for AWS control evidence. |
| [ComplianceAsCode/auditree-framework](https://github.com/ComplianceAsCode/auditree-framework) | 77 | Python | Runs compliance control checks as unit tests over collected evidence in an evidence locker. | Closest architectural ancestor: separate *fetchers* (evidence) and *checks*, with evidence kept in git. |
| [ComplianceAsCode/auditree-arboretum](https://github.com/ComplianceAsCode/auditree-arboretum) | 21 | Python | Common fetchers, checks and harvest reports for Auditree. | Library of reusable evidence fetchers. |

### GRC platforms and AI assisted compliance

| Project | Stars | Language | What it does | Relation to this project |
|---|---:|---|---|---|
| [intuitem/ciso-assistant-community](https://github.com/intuitem/ciso-assistant-community) | 4,694 | Python | GRC platform for risk management, compliance and audit, supporting 200+ frameworks with control mapping, including ISO 27001, NIST CSF and SOC 2. | Full GRC platform; its framework library is used to verify this project's catalogs. |
| [trycompai/comp](https://github.com/trycompai/comp) | 2,183 | TypeScript | AI native platform to help companies become compliant (SOC 2, ISO 27001, GDPR). | Full compliance platform with AI; this project is a lightweight analysis pipeline. |
| [strongdm/comply](https://github.com/strongdm/comply) | 1,596 | Go | Compliance automation framework focused on SOC 2: policies, procedures and evidence as documents. | Policy and procedure side that complements this project's attestations. |
| [getprobo/probo](https://github.com/getprobo/probo) | 1,558 | Go | Open source compliance platform for SOC 2, GDPR and ISO 27001. | Full platform alternative. |
| [GRCEngClub/claude-grc-engineering](https://github.com/GRCEngClub/claude-grc-engineering) | 444 | JavaScript | Open source GRC toolkit: Claude Code plugins for evidence collection, Secure Controls Framework crosswalks, multi framework gap reports and OSCAL workflows. | Similar goal (AI assisted evidence collection and multi framework gap analysis) delivered as Claude Code plugins. |
| [Polycentric-Labs/evidentia](https://github.com/Polycentric-Labs/evidentia) | 11 | Python | Python GRC tool for gap analysis, AI risk statements and OSCAL first compliance automation with evidence integrity. | Similar Python gap analysis with AI generated risk statements. |
| [rahuliitk/quicktrust](https://github.com/rahuliitk/quicktrust) | 10 | Python | Agent first open source GRC platform for compliance automation with AI. | Agentic AI approach to evidence and compliance. |

### OSCAL (machine readable control and assessment data)

| Project | Stars | Language | What it does |
|---|---:|---|---|
| [usnistgov/OSCAL](https://github.com/usnistgov/OSCAL) | 976 | XSLT | NIST's Open Security Controls Assessment Language: schemas for catalogs, profiles, system security plans and assessment results. |
| [usnistgov/oscal-content](https://github.com/usnistgov/oscal-content) | 479 | XSLT | NIST SP 800-53 and other OSCAL content. |
| [oscal-compass/compliance-trestle](https://github.com/oscal-compass/compliance-trestle) | 294 | Python | Tooling for managing compliance as code with CI and OSCAL. |

OSCAL export of assessment results is on the roadmap for this project.

## 5. Software used

| Package | Purpose | License |
|---|---|---|
| [PyYAML](https://pyyaml.org/) | catalogs, checks, attestations | MIT |
| [Requests](https://requests.readthedocs.io/) | GitHub REST API | Apache 2.0 |
| [Matplotlib](https://matplotlib.org/) and [NumPy](https://numpy.org/) | charts | Matplotlib license (PSF based), BSD 3-Clause |
| [Jinja2](https://jinja.palletsprojects.com/) and [Python-Markdown](https://python-markdown.github.io/) | HTML report | BSD 3-Clause |
| [boto3](https://github.com/boto/boto3) (optional) | AWS evidence | Apache 2.0 |
| [Anthropic Python SDK](https://github.com/anthropics/anthropic-sdk-python) (optional) | Claude narrative | MIT |
| [pytest](https://pytest.org/) | tests | MIT |
