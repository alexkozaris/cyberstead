"""Populate an empty Cyberstead database with fictional demo data.

Usage: python scripts/seed.py

Never calls Amazon Bedrock: category, tags and activity summaries come from
scripts/demo_data.py.
"""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from werkzeug.security import generate_password_hash  # noqa: E402

from app.extensions import db  # noqa: E402
from app.models import (  # noqa: E402
    FRIENDSHIP_ACCEPTED,
    FRIENDSHIP_PENDING,
    Activity,
    Friendship,
    User,
    Website,
    generate_site_number,
)
from app.services import bannerswap  # noqa: E402
from scripts import demo_data  # noqa: E402


class SeedError(RuntimeError):
    """Raised when seeding cannot proceed (for example, the database is not empty)."""


def _add_friendship(sites, requester_name, addressee_name, status, now):
    requester = sites[requester_name]
    addressee = sites[addressee_name]
    friendship = Friendship(
        requester_id=requester.id,
        addressee_id=addressee.id,
        low_id=min(requester.id, addressee.id),
        high_id=max(requester.id, addressee.id),
        status=status,
        created_at=now,
        responded_at=now if status == FRIENDSHIP_ACCEPTED else None,
    )
    db.session.add(friendship)


def _bannerswap_fields(entry):
    """Validated Website column values for an entry's optional bannerswap dict."""
    spec = entry.get("bannerswap")
    if not spec:
        return {}
    name = entry["username"]
    config = spec.get("config")
    if config is not None:
        config, errors = bannerswap.validate_config(config)
        if errors:
            raise SeedError(f"Invalid banner_config for {name}: {errors}")
    tagline, error = bannerswap.validate_tagline(spec.get("stored_tagline", ""))
    if error:
        raise SeedError(f"Invalid stored_tagline for {name}: {error}")
    source = spec.get("tagline_source", bannerswap.TAGLINE_SOURCE_DEFAULT)
    if source not in (
        bannerswap.TAGLINE_SOURCE_DEFAULT,
        bannerswap.TAGLINE_SOURCE_AI,
        bannerswap.TAGLINE_SOURCE_CUSTOM,
    ):
        raise SeedError(f"Invalid tagline_source for {name}: {source!r}")
    return {
        "bannerswap_enabled": bool(spec.get("enabled", False)),
        "bannerswap_auto_tagline": bool(spec.get("auto_tagline", True)),
        "banner_config": config,
        "stored_tagline": tagline,
        "tagline_source": source,
    }


def seed(app):
    """Insert the demo dataset. Refuses to run if any users already exist.

    Returns a dict of counts. Everything is committed in one transaction.
    """
    with app.app_context():
        if db.session.query(User.id).first() is not None:
            raise SeedError("The database already contains users; seed only runs on an empty database.")

        now = datetime.now(timezone.utc)
        password_hash = generate_password_hash(demo_data.DEMO_PASSWORD)
        sites = {}
        activity_count = 0

        try:
            for entry in demo_data.HOMESTEADS:
                user = User(username=entry["username"], password_hash=password_hash)
                db.session.add(user)
                db.session.flush()

                updates = entry["updates"]
                newest_hours = min(u["hours_ago"] for u in updates)
                published_at = now - timedelta(hours=newest_hours)

                site = Website(
                    owner_id=user.id,
                    site_number=generate_site_number(),
                    title=entry["title"],
                    content_md=entry["content_md"],
                    customisation=entry["customisation"],
                    published_title=entry["title"],
                    published_content_md=entry["content_md"],
                    published_customisation=entry["customisation"],
                    is_published=True,
                    published_at=published_at,
                    updated_at=published_at,
                    category=entry["category"],
                    tags=list(entry["tags"]),
                    classification_pending=False,
                    visitor_count=entry["visitor_count"],
                    **_bannerswap_fields(entry),
                )
                db.session.add(site)
                db.session.flush()
                sites[entry["username"]] = site

                for update in updates:
                    db.session.add(Activity(
                        website_id=site.id,
                        created_at=now - timedelta(hours=update["hours_ago"]),
                        summary=update["summary"],
                        is_generic=False,
                    ))
                    activity_count += 1

            for requester, addressee in demo_data.ACCEPTED_FRIENDSHIPS:
                _add_friendship(sites, requester, addressee, FRIENDSHIP_ACCEPTED, now)
            for requester, addressee in demo_data.PENDING_REQUESTS:
                _add_friendship(sites, requester, addressee, FRIENDSHIP_PENDING, now)

            db.session.commit()
        except Exception:
            db.session.rollback()
            raise

        return {
            "users": len(sites),
            "websites": len(sites),
            "activities": activity_count,
            "accepted": len(demo_data.ACCEPTED_FRIENDSHIPS),
            "pending": len(demo_data.PENDING_REQUESTS),
        }


def main():
    from app import create_app

    app = create_app()
    try:
        counts = seed(app)
    except SeedError as error:
        print(f"Seed aborted: {error}", file=sys.stderr)
        return 1
    print("Seeded demo data: " + ", ".join(f"{k}={v}" for k, v in counts.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
