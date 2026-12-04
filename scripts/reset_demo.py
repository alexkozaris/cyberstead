"""Reset the DEMO database: drop all tables, recreate them and reseed.

DESTRUCTIVE. Run explicitly:

    DATABASE_URL=sqlite:///cyberstead-demo.db python scripts/reset_demo.py --yes

Safety checks (all must pass, otherwise nothing is touched):
  * --yes is given,
  * APP_ENV is not "production",
  * the database is the SQLite file instance/cyberstead-demo.db.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sqlalchemy.engine import make_url  # noqa: E402

from app.extensions import db  # noqa: E402
from config import INSTANCE_DIR  # noqa: E402
from scripts.seed import seed  # noqa: E402

DEMO_DB_FILENAME = "cyberstead-demo.db"


class DemoResetRefused(RuntimeError):
    """Raised when the target database is not recognised as the demo database."""


def _sqlite_path(uri):
    """Return the resolved Path of a SQLite file URI, or None if not a file database."""
    try:
        url = make_url(str(uri))
    except Exception:
        return None
    if not url.drivername.startswith("sqlite"):
        return None
    if not url.database or url.database == ":memory:":
        return None
    path = Path(url.database)
    if not path.is_absolute():
        # Flask-SQLAlchemy resolves relative SQLite paths inside the instance dir.
        path = Path(INSTANCE_DIR) / path
    return path.resolve()


def is_demo_database(uri_or_path):
    """True only for the SQLite file cyberstead-demo.db inside the instance directory."""
    text = str(uri_or_path)
    path = _sqlite_path(text if "://" in text else f"sqlite:///{text}")
    if path is None:
        return False
    return path.name == DEMO_DB_FILENAME and path.parent == Path(INSTANCE_DIR).resolve()


def check_safe(app):
    """Raise DemoResetRefused unless this app is pointed at the demo database."""
    if app.config.get("APP_ENV") == "production":
        raise DemoResetRefused("Refusing to reset: APP_ENV is 'production'.")
    uri = app.config["SQLALCHEMY_DATABASE_URI"]
    if is_demo_database(uri):
        return
    raise DemoResetRefused(
        f"Refusing to reset '{uri}': it is not the demo database. Point DATABASE_URL at "
        f"instance/{DEMO_DB_FILENAME} (for example sqlite:///{DEMO_DB_FILENAME})."
    )


def reset(app, with_webring_input=False):
    """Drop all tables, recreate them and seed. Returns the seed counts."""
    check_safe(app)
    with app.app_context():
        db.session.remove()
        db.drop_all()
        db.create_all()
    return seed(app, with_webring_input=with_webring_input)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Reset and reseed the Cyberstead demo database.")
    parser.add_argument("--yes", action="store_true", help="confirm the destructive reset")
    parser.add_argument("--with-webring-input", action="store_true",
                        help="also seed 9 extra Homesteads in 3 clusters, in no webring")
    args = parser.parse_args(argv)

    if not args.yes:
        print("Refusing to reset without --yes. This drops every table in the demo database.", file=sys.stderr)
        return 2

    from app import create_app

    app = create_app()
    try:
        counts = reset(app, with_webring_input=args.with_webring_input)
    except DemoResetRefused as error:
        print(error, file=sys.stderr)
        return 1
    print("Demo database reset. " + ", ".join(f"{k}={v}" for k, v in counts.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
