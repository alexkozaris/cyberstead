---
inclusion: manual
---

# User Credentials

MANUAL ONLY. Read-only. Prints the usernames and the shared demo password of every account in the DEMO database (`instance/cyberstead-demo.db`). The script refuses any other database or `APP_ENV=production`.

Run exactly this command from the workspace root, change nothing else, and report its output and exit code:

```
DATABASE_URL=sqlite:///cyberstead-demo.db .venv/bin/python scripts/user_credentials.py
```

If the script refuses to run, report the refusal. Do not retry with a different database.
