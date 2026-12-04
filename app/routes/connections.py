"""Neighbours: friendship requests and the connections page.

``/neighbours/request/<site_number>`` takes the public site number of the
target Homestead. The other actions take the friendship id. All actions are
POST (CSRF protected by the app-wide CSRFProtect) and require login. The
old ``/neighbours/ring/<site_number>/previous|next|random`` links redirect to
the Homestead's page; Webring navigation lives in ``routes/rings.py``.
"""
from flask import Blueprint, abort, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from ..services import friendships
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


@bp.route("/ring/<int:site_number>/<any(previous, next, random):action>")
def legacy_ring(site_number, action):
    """Old friendship-ring links now lead to the Homestead's own page."""
    site = friendships.find_website_by_site_number(site_number)
    if site is None or not site.is_published:
        abort(404)
    return redirect(url_for(
        "websites.view", neighbourhood=canonical_segment(site), site_number=site.site_number,
    ))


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
