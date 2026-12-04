"""Run The Ringmaster from the command line.

    python scripts/ringmaster.py discover   # ONE Bedrock request, demo database only
    python scripts/ringmaster.py convert    # turn friendship rings into stored webrings

`discover` calls Amazon Bedrock. It refuses when APP_ENV is "production", or when
the database is not the demo database. `convert` never calls
Bedrock and is idempotent.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.services import ringmaster, webrings  # noqa: E402
from scripts.reset_demo import DEMO_DB_FILENAME, is_demo_database  # noqa: E402


class DiscoveryRefused(RuntimeError):
    """Raised when discovery is pointed at a database it must not touch."""


def check_safe(app):
    """Raise DiscoveryRefused unless this app uses the demo database."""
    if app.config.get("APP_ENV") == "production":
        raise DiscoveryRefused("Refusing to run: APP_ENV is 'production'.")
    uri = app.config["SQLALCHEMY_DATABASE_URI"]
    if is_demo_database(uri):
        return
    raise DiscoveryRefused(
        f"Refusing to run against '{uri}': it is not the demo database. Point DATABASE_URL at "
        f"instance/{DEMO_DB_FILENAME} (for example sqlite:///{DEMO_DB_FILENAME})."
    )


def discover(app):
    """Run one discovery request after the safety check. Returns a DiscoveryResult."""
    check_safe(app)
    with app.app_context():
        return ringmaster.run_discovery()


def convert(app):
    """Create stored webrings from friendship rings. Returns the number created."""
    with app.app_context():
        return len(webrings.convert_friendship_rings())


def _print_discovery(result):
    if not result.ok:
        print(f"The Ringmaster found nothing: {result.error}.")
    else:
        print(f"The Ringmaster created {result.rings_created} webring(s) "
              f"and {result.invitations_created} invitation(s).")
    for name, usernames in result.rings:
        print(f"{name}: invited {', '.join(usernames)}")
    for line in result.rejections:
        print(f"  rejected: {line}")
    if result.sites_cut:
        print(f"Only the {result.sites_sent} most recently published Homesteads were analysed; "
              f"{result.sites_cut} older one(s) were left out.")


def main(argv=None, app=None):
    parser = argparse.ArgumentParser(description="Run The Ringmaster.")
    parser.add_argument("command", choices=["discover", "convert"])
    args = parser.parse_args(argv)
    if app is None:
        from app import create_app
        app = create_app()
    if args.command == "convert":
        print(f"Converted {convert(app)} friendship ring(s) into webrings.")
        return 0
    try:
        result = discover(app)
    except DiscoveryRefused as error:
        print(error, file=sys.stderr)
        return 1
    _print_discovery(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
