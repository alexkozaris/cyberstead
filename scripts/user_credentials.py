"""Print the usernames and the shared password of the DEMO database accounts.

Read-only:

    DATABASE_URL=sqlite:///cyberstead-demo.db python scripts/user_credentials.py

Refuses to run unless the database is instance/cyberstead-demo.db and APP_ENV is
not "production". Passwords are stored hashed and cannot be read back. For each
user the script checks the hash against the documented demo password from
scripts/demo_data.py and prints it only on a match. Other users are marked custom.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from werkzeug.security import check_password_hash  # noqa: E402

from app.models import User  # noqa: E402
from scripts.demo_data import DEMO_PASSWORD  # noqa: E402
from scripts.reset_demo import is_demo_database  # noqa: E402


def main():
    from app import create_app

    app = create_app()
    if app.config.get("APP_ENV") == "production":
        print("Refusing: APP_ENV is 'production'.", file=sys.stderr)
        return 1
    uri = app.config["SQLALCHEMY_DATABASE_URI"]
    if not is_demo_database(uri):
        print(
            f"Refusing: '{uri}' is not the demo database. "
            "Set DATABASE_URL=sqlite:///cyberstead-demo.db.",
            file=sys.stderr,
        )
        return 1

    with app.app_context():
        rows = [
            (u.username, check_password_hash(u.password_hash, DEMO_PASSWORD))
            for u in User.query.order_by(User.username)
        ]

    width = max([len("USERNAME")] + [len(name) for name, _ in rows])
    print(f"{'USERNAME':<{width}}  PASSWORD")
    for name, is_demo_password in rows:
        shown = DEMO_PASSWORD if is_demo_password else "(custom password, not the demo password)"
        print(f"{name:<{width}}  {shown}")
    print(f"\n{len(rows)} users.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
