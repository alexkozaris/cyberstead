"""The members-only message board of a webring: one plain-text thread, newest first.

Access is current accepted membership, nothing else. Posts stay when their
author leaves the webring. No AI is involved.
"""
from ..extensions import db
from ..models import WebringPost
from . import webrings
from .webrings import WebringError

LIST_LIMIT = 50


def list_posts(ring_id, limit=LIST_LIMIT):
    """Posts of one webring, newest first."""
    return (
        WebringPost.query.filter_by(webring_id=ring_id)
        .order_by(WebringPost.created_at.desc(), WebringPost.id.desc())
        .limit(limit)
        .all()
    )


def add_post(ring, website, raw):
    """Add a post. Only an accepted member may post. Returns the post."""
    if ring is None or website is None or not webrings.is_accepted_member(ring.id, website.id):
        raise WebringError("No such board.", 404)
    body, error = webrings.clean_text(raw, webrings.POST_MIN, webrings.POST_MAX, multiline=True)
    if error:
        raise WebringError(f"Post: {error}")
    post = WebringPost(webring_id=ring.id, website_id=website.id, body=body)
    db.session.add(post)
    db.session.commit()
    return post


def delete_post(post_id, website, ring_id=None):
    """Delete your own post. 404 for a missing post, another ring, another author
    or a non-member. There is no creator moderation."""
    post = db.session.get(WebringPost, post_id) if post_id else None
    if (
        post is None
        or website is None
        or post.website_id != website.id
        or (ring_id is not None and post.webring_id != ring_id)
        or not webrings.is_accepted_member(post.webring_id, website.id)
    ):
        raise WebringError("No such post.", 404)
    db.session.delete(post)
    db.session.commit()
