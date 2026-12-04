---
inclusion: manual
---

# Reboot the Internet

MANUAL ONLY. Drops, recreates and reseeds the DEMO database (`instance/cyberstead-demo.db`). The reset script refuses any other database or `APP_ENV=production`.

Run exactly this command from the workspace root, change nothing else, and report its output and exit code:

```
DATABASE_URL=sqlite:///cyberstead-demo.db .venv/bin/python scripts/reset_demo.py --yes
```

If the script refuses to run, report the refusal. Do not retry with a different database or flags.
