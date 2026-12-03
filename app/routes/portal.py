"""Portal pages: landing page, Neighbourhood pages and tag pages."""
from flask import Blueprint, abort, render_template, request
from flask_login import current_user, login_required
from sqlalchemy import func

from ..extensions import db
from ..models import Activity, User, Website
from ..neighbourhoods import FALLBACK, NEIGHBOURHOODS, NEIGHBOURHOODS_BY_KEY, NEIGHBOURHOOD_KEYS
from ..services import friendships, recommendations, webrings
from .websites import canonical_segment

bp = Blueprint("portal", __name__)

LANDING_RECENT_LIMIT = 5


@bp.context_processor
def _neighbourhood_context():
    return {"neighbourhood_keys": NEIGHBOURHOOD_KEYS, "fallback_neighbourhood": FALLBACK}


def _published_in(key):
    """Published Homesteads in a Neighbourhood (unknown categories count as the fallback)."""
    sites = Website.query.filter(Website.is_published.is_(True)).order_by(Website.id).all()
    return [s for s in sites if (s.category if s.category in NEIGHBOURHOOD_KEYS else FALLBACK) == key]


def _webring_count():
    """Number of webrings: connected components with at least two members."""
    graph = webrings.load_graph()
    seen = set()
    total = 0
    for site_id in sorted(graph):
        if site_id in seen:
            continue
        ring = webrings.ring_for(site_id, graph)
        seen.update(ring)
        if webrings.has_ring(ring):
            total += 1
    return total


@bp.route("/")
def index():
    rows = (
        db.session.query(Website.category, func.count(Website.id))
        .filter(Website.is_published.is_(True))
        .group_by(Website.category)
        .all()
    )
    counts = {}
    for category, number in rows:
        key = category if category in NEIGHBOURHOOD_KEYS else FALLBACK
        counts[key] = counts.get(key, 0) + number
    stats = {
        "homesteads": Website.query.filter_by(is_published=True).count(),
        "webmasters": User.query.count(),
        "webrings": _webring_count(),
    }
    recent = (
        Activity.query.join(Website)
        .filter(Website.is_published.is_(True))
        .order_by(Activity.created_at.desc(), Activity.id.desc())
        .limit(LANDING_RECENT_LIMIT)
        .all()
    )
    own_site = current_user.website if current_user.is_authenticated else None
    watch = recommendations.recommend(own_site)
    return render_template(
        "portal/index.html",
        neighbourhoods=NEIGHBOURHOODS,
        counts=counts,
        stats=stats,
        recent=recent,
        watch=watch,
    )


@bp.route("/neighbourhood/<key>")
def neighbourhood(key):
    entry = NEIGHBOURHOODS_BY_KEY.get(key)
    if entry is None:
        abort(404)
    return render_template(
        "portal/neighbourhood.html",
        neighbourhood=entry,
        sites=_published_in(key),
    )


@bp.route("/tag/<tag>")
def tag(tag):
    wanted = " ".join(tag.lower().split())
    if not wanted:
        abort(404)
    sites = [
        s for s in Website.query.filter(Website.is_published.is_(True)).order_by(Website.id).all()
        if wanted in recommendations.normalise_tags(s.tags)
    ]
    return render_template("portal/tag.html", tag=wanted, sites=sites)


WHATS_NEW_PAGE_SIZE = 20


@bp.route("/whats-new")
def whats_new():
    """Activity feed: newest first, published Homesteads only, page-number pagination."""
    page = request.args.get("page", 1, type=int)
    query = (
        Activity.query.join(Website)
        .filter(Website.is_published.is_(True))
        .order_by(Activity.created_at.desc(), Activity.id.desc())
    )
    total = query.count()
    pages = max(1, -(-total // WHATS_NEW_PAGE_SIZE))
    page = min(max(page, 1), pages)
    items = query.offset((page - 1) * WHATS_NEW_PAGE_SIZE).limit(WHATS_NEW_PAGE_SIZE).all()
    return render_template(
        "portal/whats_new.html", items=items, page=page, pages=pages, total=total
    )


@bp.route("/bannerswap")
def bannerswap():
    """BannerSwap explainer page with the number of participating Homesteads."""
    participants = Website.query.filter(
        Website.is_published.is_(True), Website.bannerswap_enabled.is_(True)
    ).count()
    return render_template("portal/bannerswap.html", participants=participants)


@bp.route("/dashboard")
@login_required
def dashboard():
    """Webmaster dashboard: Homestead status, pending requests, Neighbourhood Watch."""
    website = current_user.website
    if website is None:
        return render_template("portal/dashboard.html", website=None)
    incoming, outgoing, _neighbours = friendships.connections_for(website)
    if website.is_published:
        status = "published"
    elif website.published_at is not None:
        status = "unpublished"
    else:
        status = "draft"
    return render_template(
        "portal/dashboard.html",
        website=website,
        status=status,
        neighbourhood_key=canonical_segment(website),
        incoming=incoming,
        outgoing_count=len(outgoing),
        watch=recommendations.recommend(website),
    )
