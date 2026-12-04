"""SQLAlchemy models. All timestamps are timezone-aware UTC."""
import secrets
from datetime import datetime, timezone

from flask_login import UserMixin
from sqlalchemy import CheckConstraint, UniqueConstraint

from .extensions import db, login_manager

FRIENDSHIP_PENDING = "pending"
FRIENDSHIP_ACCEPTED = "accepted"


def utcnow():
    return datetime.now(timezone.utc)


class UTCDateTime(db.TypeDecorator):
    """Stores UTC datetimes; SQLite drops tzinfo, so restore it on load."""

    impl = db.DateTime
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is not None and value.tzinfo is not None:
            value = value.astimezone(timezone.utc).replace(tzinfo=None)
        return value

    def process_result_value(self, value, dialect):
        if value is not None and value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value


class User(UserMixin, db.Model):
    __tablename__ = "user"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(32), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(UTCDateTime, nullable=False, default=utcnow)

    website = db.relationship(
        "Website", back_populates="owner", uselist=False, cascade="all, delete-orphan"
    )


class Website(db.Model):
    """A Homestead. Draft fields are private; published_* fields are public."""

    __tablename__ = "website"
    __table_args__ = (
        CheckConstraint("site_number BETWEEN 1000 AND 9999", name="ck_website_site_number"),
    )

    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(
        db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    site_number = db.Column(db.Integer, unique=True, nullable=False)

    # Draft state
    title = db.Column(db.String(120), nullable=False, default="")
    content_md = db.Column(db.Text, nullable=False, default="")
    customisation = db.Column(db.JSON, nullable=False, default=dict)

    # Public state
    published_title = db.Column(db.String(120), nullable=True)
    published_content_md = db.Column(db.Text, nullable=True)
    published_customisation = db.Column(db.JSON, nullable=True)
    is_published = db.Column(db.Boolean, nullable=False, default=False)
    published_at = db.Column(UTCDateTime, nullable=True)
    updated_at = db.Column(UTCDateTime, nullable=False, default=utcnow, onupdate=utcnow)

    # Classification metadata
    category = db.Column(db.String(32), nullable=False)
    tags = db.Column(db.JSON, nullable=False, default=list)
    classification_pending = db.Column(db.Boolean, nullable=False, default=False)

    visitor_count = db.Column(db.Integer, nullable=False, default=0, server_default="0")

    # BannerSwap
    bannerswap_enabled = db.Column(
        db.Boolean, nullable=False, default=False, server_default="0"
    )
    banner_config = db.Column(db.JSON, nullable=True)
    bannerswap_auto_tagline = db.Column(
        db.Boolean, nullable=False, default=False, server_default="0"
    )
    tagline_source = db.Column(
        db.String(10), nullable=False, default="default", server_default="default"
    )
    stored_tagline = db.Column(
        db.String(60), nullable=False, default="", server_default=""
    )

    owner = db.relationship("User", back_populates="website")
    activities = db.relationship(
        "Activity", back_populates="website", cascade="all, delete-orphan",
        order_by="Activity.created_at.desc()",
    )


class Friendship(db.Model):
    """One row per website pair. (low_id, high_id) is the canonical pair key."""

    __tablename__ = "friendship"
    __table_args__ = (
        UniqueConstraint("low_id", "high_id", name="uq_friendship_pair"),
        CheckConstraint("low_id < high_id", name="ck_friendship_ordered"),
        CheckConstraint("requester_id <> addressee_id", name="ck_friendship_not_self"),
        CheckConstraint(
            "status IN ('pending', 'accepted')", name="ck_friendship_status"
        ),
        CheckConstraint(
            "(requester_id = low_id AND addressee_id = high_id) OR "
            "(requester_id = high_id AND addressee_id = low_id)",
            name="ck_friendship_pair_matches",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    requester_id = db.Column(
        db.Integer, db.ForeignKey("website.id", ondelete="CASCADE"), nullable=False
    )
    addressee_id = db.Column(
        db.Integer, db.ForeignKey("website.id", ondelete="CASCADE"), nullable=False
    )
    low_id = db.Column(db.Integer, nullable=False, index=True)
    high_id = db.Column(db.Integer, nullable=False, index=True)
    status = db.Column(db.String(10), nullable=False, default=FRIENDSHIP_PENDING)
    created_at = db.Column(UTCDateTime, nullable=False, default=utcnow)
    responded_at = db.Column(UTCDateTime, nullable=True)

    requester = db.relationship("Website", foreign_keys=[requester_id])
    addressee = db.relationship("Website", foreign_keys=[addressee_id])


class Activity(db.Model):
    __tablename__ = "activity"

    id = db.Column(db.Integer, primary_key=True)
    website_id = db.Column(
        db.Integer, db.ForeignKey("website.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at = db.Column(UTCDateTime, nullable=False, default=utcnow, index=True)
    summary = db.Column(db.String(200), nullable=False)
    is_generic = db.Column(db.Boolean, nullable=False, default=False)

    website = db.relationship("Website", back_populates="activities")


GUESTBOOK_MESSAGE_MAX = 300


class GuestbookEntry(db.Model):
    """A plain-text guestbook message left on a Homestead (optional feature)."""

    __tablename__ = "guestbook_entry"

    id = db.Column(db.Integer, primary_key=True)
    website_id = db.Column(
        db.Integer, db.ForeignKey("website.id", ondelete="CASCADE"), nullable=False, index=True
    )
    author_id = db.Column(
        db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False
    )
    message = db.Column(db.String(GUESTBOOK_MESSAGE_MAX), nullable=False)
    created_at = db.Column(UTCDateTime, nullable=False, default=utcnow)

    website = db.relationship(
        "Website", backref=db.backref("guestbook_entries", cascade="all, delete-orphan",
                                      passive_deletes=True)
    )
    author = db.relationship("User")


WEBRING_MANUAL = "manual"
WEBRING_AI = "ai"
MEMBERSHIP_INVITED = "invited"
MEMBERSHIP_ACCEPTED = "accepted"
MEMBERSHIP_DECLINED = "declined"
MEMBERSHIP_LEFT = "left"
class Webring(db.Model):
    """A stored webring. Public state (active or not) is derived from its memberships."""
    __tablename__ = "webring"
    __table_args__ = (
        CheckConstraint("origin IN ('manual', 'ai')", name="ck_webring_origin"),
    )
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(60), nullable=False)
    description = db.Column(db.String(300), nullable=False)
    origin = db.Column(db.String(10), nullable=False)
    creator_id = db.Column(
        db.Integer, db.ForeignKey("website.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_at = db.Column(UTCDateTime, nullable=False, default=utcnow)
    creator = db.relationship("Website", foreign_keys=[creator_id])
    memberships = db.relationship(
        "WebringMembership", back_populates="webring",
        cascade="all, delete-orphan", passive_deletes=True,
        order_by="WebringMembership.website_id",
    )
    posts = db.relationship(
        "WebringPost", back_populates="webring",
        cascade="all, delete-orphan", passive_deletes=True,
    )
class WebringMembership(db.Model):
    __tablename__ = "webring_membership"
    __table_args__ = (
        UniqueConstraint("webring_id", "website_id", name="uq_webring_membership_pair"),
        CheckConstraint(
            "status IN ('invited', 'accepted', 'declined', 'left')",
            name="ck_webring_membership_status",
        ),
    )
    id = db.Column(db.Integer, primary_key=True)
    webring_id = db.Column(
        db.Integer, db.ForeignKey("webring.id", ondelete="CASCADE"), nullable=False
    )
    website_id = db.Column(
        db.Integer, db.ForeignKey("website.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status = db.Column(db.String(10), nullable=False)
    explanation = db.Column(db.String(300), nullable=True)
    invited_at = db.Column(UTCDateTime, nullable=False, default=utcnow)
    responded_at = db.Column(UTCDateTime, nullable=True)
    webring = db.relationship("Webring", back_populates="memberships")
    website = db.relationship(
        "Website",
        backref=db.backref("webring_memberships", cascade="all, delete-orphan",
                           passive_deletes=True),
    )
class WebringPost(db.Model):
    """One plain-text message on a webring's members-only board."""
    __tablename__ = "webring_post"
    __table_args__ = (db.Index("ix_webring_post_ring_created", "webring_id", "created_at"),)
    id = db.Column(db.Integer, primary_key=True)
    webring_id = db.Column(
        db.Integer, db.ForeignKey("webring.id", ondelete="CASCADE"), nullable=False
    )
    website_id = db.Column(
        db.Integer, db.ForeignKey("website.id", ondelete="CASCADE"), nullable=False
    )
    body = db.Column(db.String(500), nullable=False)
    created_at = db.Column(UTCDateTime, nullable=False, default=utcnow)
    webring = db.relationship("Webring", back_populates="posts")
    website = db.relationship(
        "Website",
        backref=db.backref("webring_posts", cascade="all, delete-orphan",
                           passive_deletes=True),
    )
SITE_NUMBER_MIN = 1000
SITE_NUMBER_MAX = 9999
SITE_NUMBER_MAX_ATTEMPTS = 50


class SiteNumberExhaustedError(RuntimeError):
    """Raised when no free site number remains in the allowed range."""


def generate_site_number(
    low=SITE_NUMBER_MIN,
    high=SITE_NUMBER_MAX,
    max_attempts=SITE_NUMBER_MAX_ATTEMPTS,
    randbelow=secrets.randbelow,
):
    """Return an unused site number in [low, high].

    Tries random values up to ``max_attempts`` times, then scans the range for
    any free number. Raises SiteNumberExhaustedError if none is free. The unique
    constraint on Website.site_number remains the final guard against races.
    """
    span = high - low + 1
    for _ in range(max_attempts):
        candidate = low + randbelow(span)
        if not db.session.query(Website.id).filter_by(site_number=candidate).first():
            return candidate

    taken = {
        n for (n,) in db.session.query(Website.site_number)
        .filter(Website.site_number.between(low, high))
    }
    free = [n for n in range(low, high + 1) if n not in taken]
    if not free:
        raise SiteNumberExhaustedError(
            f"No free site numbers remain in the range {low}-{high}."
        )
    return free[randbelow(len(free))]


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))
