---
inclusion: manual
---

# Run The Ringmaster

MANUAL ONLY. Makes ONE Amazon Bedrock request that proposes new AI webrings for the DEMO database (`instance/cyberstead-demo.db`). Needs `AI_ENABLED` and `BEDROCK_MODEL_ID`. Report-only: proposals become invitations that Webmasters must accept. The script refuses any other database or `APP_ENV=production`.

Run exactly this command from the workspace root, change nothing else, and report its output and exit code:

```
DATABASE_URL=sqlite:///cyberstead-demo.db .venv/bin/python scripts/ringmaster.py discover
```

Run it once only. If it fails or the script refuses to run, report the error. Do not retry or change the database.
