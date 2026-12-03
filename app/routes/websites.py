"""Public Homestead pages: /<Neighbourhood>/<site_number>/."""
from flask import Blueprint, abort, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from werkzeug.routing import BaseConverter

from ..extensions import db
from ..models import GUESTBOOK_MESSAGE_MAX, GuestbookEntry, Website
from ..neighbourhoods import FALLBACK, NEIGHBOURHOOD_KEYS
from ..services import bannerswap, content, customisation, friendships, webrings

bp = Blueprint("websites", __name__)

GUESTBOOK_LIMIT = 20


class NeighbourhoodConverter(BaseConverter):
    """Matches only the nine Neighbourhood keys, so it cannot shadow /login etc."""

    regex = "|".join(NEIGHBOURHOOD_KEYS)


@bp.record_once
def _register_converter(state):
    state.app.url_map.converters["neighbourhood"] = NeighbourhoodConverter


def canonical_segment(site):
    return site.category if site.category in NEIGHBOURHOOD_KEYS else FALLBACK


def _is_owner(site):
    return current_user.is_authenticated and current_user.id == site.owner_id


def _select_banner(site):
    """Banner dict for a published Participant's page, else None.

    Read-only: no counters, no Activity, no Bedrock.
    """
    if not (site.is_published and site.bannerswap_enabled):
        return None
    candidates = Website.query.filter(
        Website.is_published.is_(True),
        Website.bannerswap_enabled.is_(True),
        Website.id != site.id,
    ).all()
    viewer_site = current_user.website if current_user.is_authenticated else None
    _, _, neighbours = friendships.connections_for(site)
    selection = bannerswap.select_banner(
        site, candidates,
        viewer_site=viewer_site,
        neighbour_ids={other.id for _, other in neighbours},
    )
    if selection.kind == bannerswap.HOUSE:
        return {"kind": bannerswap.HOUSE, "house": True}
    picked = selection.website
    config, tagline = bannerswap.effective_config(picked)
    segment = canonical_segment(picked)
    return {
        "kind": bannerswap.PARTICIPANT,
        "house": False,
        "config": config,
        "tagline": tagline,
        "url": url_for("websites.view", neighbourhood=segment, site_number=picked.site_number),
        "site_number": picked.site_number,
        "neighbourhood": segment,
        "font_css": customisation.font_stack(config["font"]),
    }


@bp.route("/<neighbourhood:neighbourhood>/<int:site_number>/")
def view(neighbourhood, site_number):
    site = Website.query.filter_by(site_number=site_number).first()
    if site is None:
        abort(404)
    is_owner = _is_owner(site)
    # Only the owner may see a Homestead that is not published.
    if not is_owner and not (site.is_published and site.published_title is not None):
        abort(404)

    canonical = canonical_segment(site)
    if neighbourhood != canonical:
        return redirect(
            url_for("websites.view", neighbourhood=canonical, site_number=site.site_number),
            code=301,
        )

    if site.is_published:
        raw_title = site.published_title
        markdown = site.published_content_md
        raw_theme = site.published_customisation
    else:  # owner viewing their own unpublished Homestead: show the draft
        raw_title = site.title
        markdown = site.content_md
        raw_theme = site.customisation

    theme, errors = customisation.validate(raw_theme or {})
    if errors:
        theme = customisation.default_customisation()

    visitor_count = site.visitor_count
    if not is_owner:
        # Single atomic UPDATE ... SET visitor_count = visitor_count + 1.
        Website.query.filter_by(id=site.id).update(
            {Website.visitor_count: Website.visitor_count + 1},
            synchronize_session=False,
        )
        db.session.commit()
        db.session.refresh(site)
        visitor_count = site.visitor_count

    ring = None
    if theme.get("webring_panel") and site.is_published:
        members = webrings.ring_for_website(site.id)
        if webrings.has_ring(members):
            ring = {
                "count": webrings.member_count(members),
                "previous_url": url_for("connections.ring_previous", site_number=site.site_number),
                "next_url": url_for("connections.ring_next", site_number=site.site_number),
                "random_url": url_for("connections.ring_random", site_number=site.site_number),
            }

    # Offer "Request to be Neighbours" to logged-in visitors with a Homestead
    # who are not the owner and have no existing request or friendship.
    can_request = (
        current_user.is_authenticated
        and not is_owner
        and site.is_published
        and current_user.website is not None
        and friendships.find_between(current_user.website.id, site.id) is None
    )

    guestbook_entries = None
    if theme.get("guestbook") and site.is_published:
        guestbook_entries = (
            GuestbookEntry.query.filter_by(website_id=site.id)
            .order_by(GuestbookEntry.created_at.desc(), GuestbookEntry.id.desc())
            .limit(GUESTBOOK_LIMIT)
            .all()
        )

    bannerswap_ad = _select_banner(site)

    return render_template(
        "homestead/page.html",
        bannerswap_ad=bannerswap_ad,
        guestbook_entries=guestbook_entries,
        canonical=canonical,
        guestbook_error=request.args.get("gb") == "invalid",
        site=site,
        title=raw_title or "Untitled Homestead",
        content_html=content.render_markdown(markdown),
        theme=theme,
        font_css=customisation.font_stack(theme["font"]),
        visitor_count=visitor_count,
        ring=ring,
        can_request=can_request,
    )


def _guestbook_site(site_number):
    """Published Homestead with the guestbook enabled, else 404."""
    site = Website.query.filter_by(site_number=site_number).first()
    if site is None or not site.is_published:
        abort(404)
    theme, errors = customisation.validate(site.published_customisation or {})
    if errors or not theme.get("guestbook"):
        abort(404)
    return site


def _back_to_site(site, error=False):
    url = url_for("websites.view", neighbourhood=canonical_segment(site),
                  site_number=site.site_number)
    if error:
        url += "?gb=invalid"
    return redirect(url + "#guestbook")


@bp.route("/<neighbourhood:neighbourhood>/<int:site_number>/guestbook", methods=["POST"])
@login_required
def sign_guestbook(neighbourhood, site_number):
    site = _guestbook_site(site_number)
    message = " ".join(request.form.get("message", "").split())  # trim, collapse whitespace
    if not message or len(message) > GUESTBOOK_MESSAGE_MAX:
        return _back_to_site(site, error=True)
    db.session.add(GuestbookEntry(website_id=site.id, author_id=current_user.id, message=message))
    db.session.commit()
    return _back_to_site(site)


@bp.route(
    "/<neighbourhood:neighbourhood>/<int:site_number>/guestbook/<int:entry_id>/delete",
    methods=["POST"],
)
@login_required
def delete_guestbook_entry(neighbourhood, site_number, entry_id):
    site = Website.query.filter_by(site_number=site_number).first()
    if site is None:
        abort(404)
    entry = db.session.get(GuestbookEntry, entry_id)
    if entry is None or entry.website_id != site.id:
        abort(404)
    if not (_is_owner(site) or entry.author_id == current_user.id):
        abort(403)
    db.session.delete(entry)
    db.session.commit()
    return _back_to_site(site)
