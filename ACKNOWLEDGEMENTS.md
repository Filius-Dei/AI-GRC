# Acknowledgements

This project stands on the work of standards bodies and open source communities.
Thank you to:

* **NIST** for the Cybersecurity Framework 2.0. Subcategory text in
  `grc_ai/data/frameworks/nist_csf_2_0.yaml` is taken from NIST CSWP 29, a work of the
  U.S. Government that is not subject to copyright protection in the United States.
* **ISO/IEC JTC 1/SC 27** for ISO/IEC 27001:2022 and ISO/IEC 27002:2022. Only control
  identifiers and short titles are referenced here; please purchase the standards from
  ISO or your national standards body.
* **The AICPA** for the 2017 Trust Services Criteria (revised points of focus 2022) and
  the SOC 2 examination framework. Criterion identifiers are referenced; summaries are
  this project's own paraphrases.
* **intuitem and the CISO Assistant community** for publishing machine readable
  framework libraries, which this project uses as an independent cross-check of its
  catalogs ([`scripts/verify_catalogs.py`](scripts/verify_catalogs.py)).
* **The ComplianceAsCode Auditree project** for the fetchers plus checks plus evidence
  locker pattern that inspired this project's collectors, checks and evidence branch.
* **The OpenSSF Scorecard project** for the repository security checks that informed
  the GitHub checks in this project.
* **The Center for Internet Security** for the CIS AWS Foundations Benchmark, the
  source of several AWS check thresholds.
* **Prowler, ScoutSuite, Cloud Custodian, Steampipe, ScubaGear, Comply, Probo, Comp AI,
  the GRC Engineering Club, Evidentia, QuickTrust and the NIST OSCAL team**, whose
  projects are catalogued in [SOURCES.md](SOURCES.md) and shaped the design and scope.
* **Anthropic** for Claude and the Anthropic Python SDK used for the optional narrative.
* The maintainers of **Matplotlib, NumPy, Jinja2, Python-Markdown, PyYAML, Requests,
  boto3 and pytest**.

No endorsement by any of these organizations or projects is implied.
