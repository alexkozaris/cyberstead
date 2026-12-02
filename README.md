# Cyberstead

1998 presentation. 2026 intelligence. A revival of late-1990s personal homepages (Homesteads) with AI-assisted discovery, friendships and webrings. Built as a hackathon project with Kiro.

## Setup

Requires Python 3 and [uv](https://docs.astral.sh/uv/).

```
uv venv
source .venv/bin/activate
uv pip install -r requirements.txt
cp .env.example .env    # optional; local defaults work without it
python run.py
```

The development server binds to `127.0.0.1` only.

## Configuration

All settings are environment variables, documented in `.env.example`:

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Flask session and CSRF signing key |
| `DATABASE_URL` | SQLite location (kept in the Flask `instance/` directory) |
| `APP_ENV` | `development`, `production` or `testing` |
| `AWS_REGION` | AWS region for Amazon Bedrock |
| `BEDROCK_MODEL_ID` | Bedrock model identifier (placeholder, set your own) |
| `AI_CONNECT_TIMEOUT`, `AI_READ_TIMEOUT` | Bedrock timeouts in seconds |
| `AI_ENABLED` | Set to `false` to disable inference |
| `DEMO_MODE` | Enables demonstration tooling |

Bedrock uses the standard AWS credential provider chain. The app works without Bedrock; publishing falls back to generic activity entries. The model only extracts interest tags and update summaries. It never picks a Neighbourhood; the Webmaster chooses it when claiming a Homestead.

## Tests

```
pytest
```

Tests use an isolated SQLite database and mock Bedrock. No AWS credentials are needed.

## Demo data

Fictional demo data (12 Homesteads, two webrings, pending requests, recent activity, predefined tags and summaries; each Neighbourhood is chosen by the Webmaster) lives in `scripts/demo_data.py`. Seeding never calls Bedrock.

**Demo logins:** every demo user shares the password `cyberstead-demo-1998`. Usernames: `turbo_tony`, `marge_roadtrips`, `starry_sue`, `mulder_wannabe`, `rom_hoarder`, `dusty_dave`, `pixel_pete`, `thrash_terry`, `garage_gail`, `toastmaster_ted`, `whiskers_wendy`, `reef_ruth`.

Reset and reseed the demo database (destructive, explicit only):

```
DATABASE_URL=sqlite:///cyberstead-demo.db python scripts/reset_demo.py --yes
```

The script refuses to run unless `--yes` is given, `APP_ENV` is not `production`, and the database is `instance/cyberstead-demo.db` (or `DEMO_MODE=1` is set, which skips the filename check, so use it only with a throwaway database). Then start the app against the same database:

```
DATABASE_URL=sqlite:///cyberstead-demo.db python run.py
```

`python scripts/seed.py` seeds an empty database without resetting it, and refuses if users already exist.
