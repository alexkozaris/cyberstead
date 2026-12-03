"""Draft saving, publication and unpublication (Req 8).

Handlers call these functions and act on the returned result objects. Nothing
here touches Flask request state.

Publish flow:
    1. validate the draft
    2. decide whether the change is substantive (title or Markdown differs from
       the last published copy, or this is the first publication)
    3. [seam] pre-transaction classification, see ``_classify_for_publish``
    4. one transaction: copy draft -> published, set timestamps, add Activity
"""
import logging
from dataclasses import dataclass, field

from ..extensions import db
from ..models import Activity, utcnow
from . import bannerswap, classification, customisation

logger = logging.getLogger(__name__)

TITLE_MAX_LENGTH = 120
CONTENT_MAX_LENGTH = 50000
GENERIC_SUMMARY = "The Webmaster updated this Homestead."
FIRST_PUBLISH_SUMMARY = "The Webmaster opened this Homestead."


@dataclass
class SaveResult:
    ok: bool
    errors: dict = field(default_factory=dict)


@dataclass
class PublishResult:
    ok: bool
    errors: dict = field(default_factory=dict)
    substantive: bool = False
    first_publish: bool = False
    activity: Activity | None = None


@dataclass
class UnpublishResult:
    ok: bool
    was_published: bool = False


def _validate_draft_fields(title, content_md, custom):
    """Return ``(clean_customisation, errors)`` for draft input."""
    errors = {}
    if not isinstance(title, str):
        errors["title"] = "Title must be text."
    elif len(title.strip()) > TITLE_MAX_LENGTH:
        errors["title"] = f"Title must be {TITLE_MAX_LENGTH} characters or fewer."
    if not isinstance(content_md, str):
        errors["content_md"] = "Content must be text."
    elif len(content_md) > CONTENT_MAX_LENGTH:
        errors["content_md"] = f"Content must be {CONTENT_MAX_LENGTH} characters or fewer."
    clean, custom_errors = customisation.validate(custom)
    errors.update(custom_errors)
    return clean, errors


def save_draft(website, title, content_md, custom):
    """Validate and store draft fields. Never changes the public state.

    On any validation error nothing is persisted (Req 6.3).
    """
    clean, errors = _validate_draft_fields(title, content_md, custom)
    if errors:
        return SaveResult(ok=False, errors=errors)
    website.title = title.strip()
    website.content_md = content_md
    website.customisation = clean
    db.session.commit()
    return SaveResult(ok=True)


def is_substantive_change(website):
    """True when the draft's title or content differs from the published copy.

    A Homestead that has never been published is always substantive.
    Customisation is deliberately ignored.
    """
    if website.published_title is None or website.published_content_md is None:
        return True
    return (
        website.title != website.published_title
        or website.content_md != website.published_content_md
    )


def _classify_for_publish(website, previous):
    """Classify the draft before the write transaction (no DB writes).

    ``previous`` is ``(published_title, published_content_md)`` captured before
    the draft overwrites it, or ``None`` on first publication. Returns a
    ``ClassificationResult``; never raises.
    """
    return classification.classify(
        (website.title, website.content_md),
        previous,
        want_tagline=_want_tagline(website),
    )


def _want_tagline(website):
    """True when the Webmaster opted in and has no custom tagline (Req 4.2, 4.3)."""
    return bool(
        website.bannerswap_auto_tagline and website.tagline_source != "custom"
    )


def _apply_classification(website, result):
    """Apply a classification result inside the transaction.

    Returns ``(summary, is_generic)`` for the Activity. On success sets
    tags and clears the pending flag. Never touches category. On failure previous metadata is
    kept and the flag is set. If AI is disabled by configuration nothing was
    attempted, so the flag is left alone.
    """
    if result is not None and result.ok:
        website.tags = list(result.tags)
        website.classification_pending = False
        if _want_tagline(website):
            bannerswap.apply_tagline(website, result.tagline)
        return result.summary, False
    if result is not None and result.error != classification.ERR_DISABLED:
        website.classification_pending = True
    return GENERIC_SUMMARY, True


def reclassify(website):
    """Retry classification of the published content. Returns True on success.

    Updates metadata, clears the pending flag and replaces the summary of the
    latest generic Activity. Nothing is changed on failure.
    """
    if not website.is_published or website.published_content_md is None:
        return False
    result = classification.classify(
        (website.published_title, website.published_content_md),
        None,
        want_tagline=_want_tagline(website),
    )
    if not result.ok:
        return False
    try:
        website.tags = list(result.tags)
        website.classification_pending = False
        if _want_tagline(website):
            bannerswap.apply_tagline(website, result.tagline)
        latest = (
            Activity.query.filter_by(website_id=website.id, is_generic=True)
            .order_by(Activity.created_at.desc(), Activity.id.desc())
            .first()
        )
        if latest is not None:
            latest.summary = result.summary[:200]
            latest.is_generic = False
        db.session.commit()
    except Exception:
        db.session.rollback()
        logger.exception("Reclassification failed for website %s", website.id)
        return False
    return True


def publish(website):
    """Publish the draft. Returns a PublishResult.

    Validates, copies draft -> published and, for substantive changes, adds an
    Activity, all in one transaction. Customisation-only changes add no
    Activity and make no classification call.
    """
    clean, errors = _validate_draft_fields(
        website.title, website.content_md, website.customisation
    )
    if not (website.title or "").strip():
        errors["title"] = "A title is required to publish."
    if errors:
        return PublishResult(ok=False, errors=errors)

    first_publish = website.published_title is None
    substantive = is_substantive_change(website)
    previous = (
        None if first_publish
        else (website.published_title, website.published_content_md)
    )

    # Seam: anything slow (Bedrock) happens here, before the write transaction.
    classification = _classify_for_publish(website, previous) if substantive else None

    try:
        activity = None
        website.published_title = website.title
        website.published_content_md = website.content_md
        website.published_customisation = clean
        website.is_published = True
        website.published_at = utcnow()

        if substantive:
            summary, is_generic = _apply_classification(website, classification)
            if is_generic and first_publish:
                summary = FIRST_PUBLISH_SUMMARY
            activity = Activity(
                website=website,
                summary=summary[:200],
                is_generic=is_generic,
            )
            db.session.add(activity)
        db.session.commit()
    except Exception:
        db.session.rollback()
        logger.exception("Publication failed for website %s", website.id)
        raise

    return PublishResult(
        ok=True,
        substantive=substantive,
        first_publish=first_publish,
        activity=activity,
    )


def unpublish(website):
    """Hide the Homestead. Published fields are kept as classification context."""
    was_published = bool(website.is_published)
    if was_published:
        website.is_published = False
        db.session.commit()
    return UnpublishResult(ok=True, was_published=was_published)
