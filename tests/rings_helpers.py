"""Shared helpers for the webring tests (Hypothesis-friendly database reset)."""
from datetime import datetime, timezone

from hypothesis import HealthCheck, settings

from app.extensions import db
from app.models import (
    Activity, Friendship, User, Webring, WebringMembership, WebringPost, Website,
)

PURE = settings(max_examples=50, deadline=None)
DB_BACKED = settings(
    max_examples=20, deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)


def make_site(number, published=True, category="QuarterMile"):
    """Create a user and Homestead whose id-independent site number is 1000 + number."""
    user = User(username=f"user{number}", password_hash="x")
    db.session.add(user)
    db.session.flush()
    site = Website(
        owner_id=user.id, site_number=1000 + number, title=f"Site {number}",
        content_md="body", customisation={}, category=category, tags=[],
    )
    if published:
        site.is_published = True
        site.published_title = f"Site {number} public"
        site.published_content_md = "body"
        site.published_customisation = {}
        site.published_at = datetime.now(timezone.utc)
    db.session.add(site)
    db.session.commit()
    return site


def reset_db():
    """Empty every table the webring tests touch, so each example starts clean."""
    db.session.rollback()
    for model in (WebringPost, WebringMembership, Webring, Friendship, Activity, Website, User):
        db.session.query(model).delete()
    db.session.commit()
    db.session.expire_all()


def friendship_snapshot():
    return sorted(
        (f.id, f.low_id, f.high_id, f.requester_id, f.status)
        for f in Friendship.query.all()
    )


def membership_snapshot(exclude_ring=None):
    return sorted(
        (m.id, m.webring_id, m.website_id, m.status, m.explanation)
        for m in WebringMembership.query.all() if m.webring_id != exclude_ring
    )
