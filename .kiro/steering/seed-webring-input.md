---
inclusion: manual
---

# Seed Webring Input

MANUAL ONLY. Drops and reseeds the DEMO database (`instance/cyberstead-demo.db`) with the standard demo data plus 9 extra Homesteads in 3 cross-Neighbourhood clusters that are not yet in any webring. The reset script refuses any other database or `APP_ENV=production`.

Run exactly this command from the workspace root, change nothing else, and report its output and exit code:

```
DATABASE_URL=sqlite:///cyberstead-demo.db .venv/bin/python scripts/reset_demo.py --yes --with-webring-input
```

If the script refuses to run, report the refusal. Do not retry with a different database or flags.

Next step: run `/run-the-ringmaster`.
