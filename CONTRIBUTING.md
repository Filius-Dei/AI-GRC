# Contributing

Contributions are welcome, especially new collectors (Azure, Google Cloud, Okta,
Microsoft 365, Google Workspace, Jira), new checks and mapping reviews.

1. Add or change checks in `grc_ai/data/checks.yaml`. Every check needs a likelihood,
   impact, effort, remediation and mappings for all three frameworks (an empty list is
   allowed where nothing fits).
2. Read the official control text before adding a mapping, and explain unusual
   mappings in the pull request. Mappings are the heart of this project's accuracy.
3. Run the checks before opening a pull request:

```bash
pip install -e ".[dev]"
ai-grc validate
pytest -q
python scripts/verify_catalogs.py
ai-grc crosswalk --out docs/CROSSWALK.md
```

Collectors must never guess: if a value cannot be read, record it in `errors` so the
check reports `not_collected`.
