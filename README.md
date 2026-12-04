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

`python run.py` starts Gunicorn (`gunicorn run:app`, configured in `gunicorn.conf.py`). It binds to `127.0.0.1` only and uses port 5000, or `PORT` if set.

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

Bedrock uses the standard AWS credential provider chain. The app works without Bedrock; publishing falls back to generic activity entries. The model only extracts interest tags and update summaries. It never picks a Neighbourhood; the Webmaster chooses it when claiming a Homestead.

## Tests

```
pytest
```

Tests use an isolated SQLite database and mock Bedrock. No AWS credentials are needed.

## Demo data

Fictional demo data (12 Homesteads, six webrings, pending requests and invitations, board posts, recent activity, predefined tags and summaries; each Neighbourhood is chosen by the Webmaster) lives in `scripts/demo_data.py`. Seeding never calls Bedrock.

The demo has three manual webrings (two converted from friendship groups) and three AI webrings, including a cross-Neighbourhood one, The Analog Afterlife. Log in as `garage_gail` to accept an invitation on The Ringmaster page, follow links between rings and post on a members-only board.

## Webrings and The Ringmaster

A webring is a stored group of Homesteads. A Homestead's page shows a webring widget (Previous, Random, Next, Members) for every ring it has accepted membership in, whether a Webmaster started the ring or The Ringmaster found it. Friendships no longer create rings. Members of a ring can read and post on its board.

- **Start a ring or answer invitations:** use The Ringmaster page in the portal.
- **Run The Ringmaster (manual, calls Bedrock):** the "Run The Ringmaster" hook, or `DATABASE_URL=sqlite:///cyberstead-demo.db .venv/bin/python scripts/ringmaster.py discover`. It makes one request and creates invitations only. It refuses any database other than the demo database and refuses `APP_ENV=production`. Needs `AI_ENABLED` and `BEDROCK_MODEL_ID`.
- **Existing databases:** run `.venv/bin/python scripts/ringmaster.py convert` once to turn existing friendship groups into webrings. It is safe to repeat.

**Demo logins:** every demo user shares the password `cyberstead-demo-1998`. Usernames: `turbo_tony`, `marge_roadtrips`, `starry_sue`, `mulder_wannabe`, `rom_hoarder`, `dusty_dave`, `pixel_pete`, `thrash_terry`, `garage_gail`, `toastmaster_ted`, `whiskers_wendy`, `reef_ruth`.

Reset and reseed the demo database (destructive, explicit only):

```
DATABASE_URL=sqlite:///cyberstead-demo.db python scripts/reset_demo.py --yes
```

The script refuses to run unless `--yes` is given, `APP_ENV` is not `production`, and the database is `instance/cyberstead-demo.db`. Then start the app against the same database:

```
DATABASE_URL=sqlite:///cyberstead-demo.db python run.py
```

Optional extra dataset ("Webring input"): add `--with-webring-input` to `scripts/reset_demo.py` or `scripts/seed.py` to also seed 9 extra Homesteads in 3 cross-Neighbourhood clusters (fabrication, urban exploration, late-night projects). They are in no webring or friendship, so The Ringmaster has new groups to find. Without the option the standard 12-site seed is unchanged. Two manual slash commands go together: **/seed-webring-input** (reset the demo database with the extra sites), then **/run-the-ringmaster** (calls Bedrock).

`python scripts/seed.py` seeds an empty database without resetting it, and refuses if users already exist.
