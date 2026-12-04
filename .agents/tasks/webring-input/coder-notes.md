# Coder notes: webring-input (nothing committed)
Changed: scripts/seed.py (`seed(app, with_webring_input=False)`, `--with-webring-input`), scripts/reset_demo.py (flag forwarded), .kiro/hooks/seed-webring-input.json, tests/test_seed_webring_input.py, README.md.
Ran:
- `.venv/bin/python -m pytest -q`: 468 passed (before a tidy-up of unused names in the new test file; rerun below).
- `reset_demo.py --yes --with-webring-input` on demo DB: users=21, websites=21; sqlite count 21.
- `reset_demo.py --yes` last: users=12, websites=12; sqlite count 12.
No Bedrock/ringmaster calls.
- Rerun of seed tests after tidy-up: passed.
