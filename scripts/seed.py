"""Populate an empty Cyberstead database with fictional demo data.

Usage: python scripts/seed.py [--with-webring-input]

Never calls Amazon Bedrock: category, tags and activity summaries come from
scripts/demo_data.py.
"""
import argparse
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
    MEMBERSHIP_ACCEPTED,
    MEMBERSHIP_DECLINED,
    MEMBERSHIP_INVITED,
    MEMBERSHIP_LEFT,
    WEBRING_AI,
    WEBRING_MANUAL,
    Friendship,
    User,
    Webring,
    WebringMembership,
    WebringPost,
    Website,
    generate_site_number,
)
from app.services import bannerswap, webrings  # noqa: E402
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


_MEMBERSHIP_STATUSES = (
    MEMBERSHIP_ACCEPTED, MEMBERSHIP_INVITED, MEMBERSHIP_DECLINED, MEMBERSHIP_LEFT,
)


def _site(sites, username, context):
    if username not in sites:
        raise SeedError(f"Unknown username {username!r} in {context}.")
    return sites[username]


def _clean(raw, min_len, max_len, context, multiline=False):
    text, error = webrings.clean_text(raw, min_len, max_len, multiline=multiline)
    if error:
        raise SeedError(f"Invalid {context}: {error}")
    return text


def _add_webring(sites, entry, now):
    name = _clean(entry["name"], webrings.NAME_MIN, webrings.NAME_MAX, f"webring name {entry['name']!r}")
    description = _clean(entry["description"], webrings.DESCRIPTION_MIN,
                         webrings.DESCRIPTION_MAX, f"description of {name!r}")
    origin = entry["origin"]
    if origin not in (WEBRING_MANUAL, WEBRING_AI):
        raise SeedError(f"Invalid origin {origin!r} for {name!r}.")
    creator = None
    if origin == WEBRING_MANUAL:
        creator = _site(sites, entry["creator"], f"creator of {name!r}")
    ring = Webring(name=name, description=description, origin=origin,
                   creator_id=creator.id if creator else None, created_at=now)
    for username, status, explanation in entry["members"]:
        site = _site(sites, username, f"members of {name!r}")
        if status not in _MEMBERSHIP_STATUSES:
            raise SeedError(f"Invalid status {status!r} for {username} in {name!r}.")
        if explanation is not None:
            explanation = _clean(explanation, webrings.NOTE_MIN, webrings.NOTE_MAX,
                                 f"explanation for {username} in {name!r}")
        ring.memberships.append(WebringMembership(
            website_id=site.id, status=status, explanation=explanation, invited_at=now,
            responded_at=None if status == MEMBERSHIP_INVITED else now,
        ))
    db.session.add(ring)
    db.session.flush()


def _seed_webrings(sites, now):
    """Convert the friendship rings, then add the demo webrings and board posts."""
    webrings.convert_friendship_rings()
    for entry in demo_data.WEBRINGS:
        _add_webring(sites, entry, now)
    by_name = {ring.name: ring for ring in Webring.query.all()}
    for ring_name, username, body, hours_ago in demo_data.BOARD_POSTS:
        ring = by_name.get(ring_name)
        if ring is None:
            raise SeedError(f"Unknown webring {ring_name!r} in BOARD_POSTS.")
        site = _site(sites, username, f"BOARD_POSTS for {ring_name!r}")
        if not webrings.is_accepted_member(ring.id, site.id):
            raise SeedError(f"{username} is not an accepted member of {ring_name!r}.")
        text = _clean(body, webrings.POST_MIN, webrings.POST_MAX,
                      f"board post by {username}", multiline=True)
        db.session.add(WebringPost(
            webring_id=ring.id, website_id=site.id, body=text,
            created_at=now - timedelta(hours=hours_ago),
        ))


def seed(app, with_webring_input=False):
    """Insert the demo dataset. Refuses to run if any users already exist.

    With with_webring_input, also seeds EXTRA_HOMESTEADS (in no friendship or webring).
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
            entries = list(demo_data.HOMESTEADS)
            if with_webring_input:
                entries += demo_data.EXTRA_HOMESTEADS
            for entry in entries:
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
            _seed_webrings(sites, now)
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
            "webrings": Webring.query.count(),
            "board_posts": WebringPost.query.count(),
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
