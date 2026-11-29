# Security policy

## Reporting a vulnerability

Please report vulnerabilities privately through GitHub's
[private vulnerability reporting](https://github.com/Filius-Dei/ai-grc/security/advisories/new)
for this repository. Do not open a public issue for security problems.

Include the affected version or commit, steps to reproduce and the impact you expect.
You can expect an acknowledgement within 5 business days and a status update within
14 days.

## Handling of evidence and credentials

* Collectors are read only. Use least privilege credentials (a repository scoped
  token for GitHub, the `SecurityAudit` policy for AWS).
* Evidence snapshots can contain sensitive configuration details. If you run the tool
  for a private organization, keep snapshots and reports in a private repository.
* The optional Claude narrative receives only aggregated results, never raw evidence
  or credentials.
