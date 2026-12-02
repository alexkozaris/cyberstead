"""Neighbours: friendship requests and the connections page.

``/neighbours/request/<site_number>`` takes the public site number of the
target Homestead. The other actions take the friendship id. All actions are
POST (CSRF protected by the app-wide CSRFProtect) and require login. The
Webring routes (``/neighbours/ring/<site_number>/previous|next|random``) are
public GET redirects to the target member's canonical URL.
"""
from flask import Blueprint, abort, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..models import Website
from ..services import friendships, webrings
from ..services.friendships import FriendshipError
from .websites import canonical_segment

bp = Blueprint("connections", __name__, url_prefix="/neighbours")


def _own_website():
    return current_user.website


def _back():
    return redirect(url_for("connections.index"))


def _act(action, success_message, friendship_id):
    """Run action(friendship_id, actor_website) for the current user's Homestead."""
    website = _own_website()
    if website is None:
        flash("Claim your Homestead first.")
        return redirect(url_for("editor.claim"))
    try:
        action(friendship_id, website)
    except FriendshipError as error:
        if error.status in (403, 404):
            abort(error.status)
        flash(error.message)
        return _back()
    flash(success_message)
    return _back()


def _ring_redirect(site_number, pick):
    """Redirect to the ring member chosen by pick(ring, current_id); 404 if no ring."""
    site = friendships.find_website_by_site_number(site_number)
    if site is None or not site.is_published:
        abort(404)
    ring = webrings.ring_for_website(site.id)
    if not webrings.has_ring(ring):
        abort(404)
    target_id = pick(ring, site.id)
    target = db.session.get(Website, target_id) if target_id is not None else None
    if target is None:
        abort(404)
    return redirect(url_for(
        "websites.view", neighbourhood=canonical_segment(target), site_number=target.site_number,
    ))


@bp.route("/ring/<int:site_number>/previous")
def ring_previous(site_number):
    return _ring_redirect(site_number, lambda ring, me: webrings.prev_next(ring, me)[0])


@bp.route("/ring/<int:site_number>/next")
def ring_next(site_number):
    return _ring_redirect(site_number, lambda ring, me: webrings.prev_next(ring, me)[1])


@bp.route("/ring/<int:site_number>/random")
def ring_random(site_number):
    return _ring_redirect(site_number, webrings.random_member)


@bp.route("/")
@login_required
def index():
    website = _own_website()
    if website is None:
        return redirect(url_for("editor.claim"))
    incoming, outgoing, neighbours = friendships.connections_for(website)
    return render_template(
        "connections/index.html",
        website=website, incoming=incoming, outgoing=outgoing, neighbours=neighbours,
    )


@bp.route("/request/<int:site_number>", methods=["POST"])
@login_required
def request_neighbour(site_number):
    website = _own_website()
    if website is None:
        flash("Claim your Homestead first.")
        return redirect(url_for("editor.claim"))
    target = friendships.find_website_by_site_number(site_number)
    try:
        friendships.request_friendship(website, target)
    except FriendshipError as error:
        if target is None or error.status == 404:
            abort(404)
        flash(error.message)
        return _back()
    flash("Neighbour request sent!")
    return _back()


@bp.route("/accept/<int:friendship_id>", methods=["POST"])
@login_required
def accept(friendship_id):
    return _act(friendships.accept, "You are now Neighbours!", friendship_id)


@bp.route("/decline/<int:friendship_id>", methods=["POST"])
@login_required
def decline(friendship_id):
    return _act(friendships.decline, "Request declined.", friendship_id)


@bp.route("/cancel/<int:friendship_id>", methods=["POST"])
@login_required
def cancel(friendship_id):
    return _act(friendships.cancel, "Request cancelled.", friendship_id)


@bp.route("/remove/<int:friendship_id>", methods=["POST"])
@login_required
def remove(friendship_id):
    return _act(friendships.remove, "Neighbour removed.", friendship_id)
