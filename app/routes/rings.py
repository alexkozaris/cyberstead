"""Webrings: directory, detail, ring-scoped navigation, The Ringmaster page and boards.

Navigation, directory, detail and board routes never call Bedrock. Every POST
is CSRF protected by the app-wide CSRFProtect and acts only on the current
user's own Homestead.
"""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..models import Webring, Website
from ..services import board, webrings
from ..services.webrings import WebringError
from .portal import _neighbourhood_context
from .websites import canonical_segment

bp = Blueprint("rings", __name__)
bp.context_processor(_neighbourhood_context)  # names used by portal/_homestead_list.html


def _own_website():
    return current_user.website if current_user.is_authenticated else None


def _active_ring_or_404(ring_id):
    """(Webring, member_ids) for an Active_Webring, else 404."""
    ring = db.session.get(Webring, ring_id)
    members = webrings.active_member_ids(ring_id) if ring is not None else []
    if ring is None or not webrings.has_ring(members):
        abort(404)
    return ring, members


def _members_only(ring_id):
    """(Webring, own Website) for an accepted member, else 404 for everyone else."""
    site = _own_website()
    ring = db.session.get(Webring, ring_id)
    if ring is None or site is None or not webrings.is_accepted_member(ring_id, site.id):
        abort(404)
    return ring, site


def _fail(error):
    """403 and 404 abort; other messages are flashed."""
    if error.status in (403, 404):
        abort(error.status)
    flash(error.message)


# --- Directory, detail, navigation -----------------------------------------

@bp.route("/rings/")
def directory():
    rows = []
    for ring in Webring.query.order_by(Webring.id).all():
        members = webrings.active_member_ids(ring.id)
        if webrings.has_ring(members):
            rows.append({"webring": ring, "count": webrings.member_count(members)})
    return render_template("rings/directory.html", rings=rows)


@bp.route("/rings/<int:ring_id>/")
def detail(ring_id):
    ring, member_ids = _active_ring_or_404(ring_id)
    sites = Website.query.filter(Website.id.in_(member_ids)).order_by(Website.id).all()
    own = _own_website()
    return render_template(
        "rings/detail.html",
        webring=ring, sites=sites, count=len(sites),
        is_member=own is not None and webrings.is_accepted_member(ring_id, own.id),
    )


def _navigate(ring_id, site_number, pick):
    ring, members = _active_ring_or_404(ring_id)
    site = Website.query.filter_by(site_number=site_number).first()
    if site is None or site.id not in members:
        abort(404)
    target_id = pick(members, site.id)
    target = db.session.get(Website, target_id) if target_id is not None else None
    if target is None:
        abort(404)
    return redirect(url_for(
        "websites.view", neighbourhood=canonical_segment(target),
        site_number=target.site_number, ring=ring.id,
    ))


@bp.route("/rings/<int:ring_id>/from/<int:site_number>/previous")
def ring_previous(ring_id, site_number):
    return _navigate(ring_id, site_number, lambda m, me: webrings.prev_next(m, me)[0])


@bp.route("/rings/<int:ring_id>/from/<int:site_number>/next")
def ring_next(ring_id, site_number):
    return _navigate(ring_id, site_number, lambda m, me: webrings.prev_next(m, me)[1])


@bp.route("/rings/<int:ring_id>/from/<int:site_number>/random")
def ring_random(ring_id, site_number):
    return _navigate(ring_id, site_number, webrings.random_member)


# --- The Ringmaster page ----------------------------------------------------

@bp.route("/ringmaster/")
@login_required
def ringmaster():
    site = _own_website()
    if site is None:
        return redirect(url_for("editor.claim"))
    memberships = webrings.memberships_for(site)
    created = Webring.query.filter_by(creator_id=site.id).order_by(Webring.id).all()
    return render_template(
        "rings/ringmaster.html",
        website=site,
        invitations=webrings.invitations_for(site),
        memberships=memberships,
        created=created,
    )


def _back_to_ringmaster():
    return redirect(url_for("rings.ringmaster"))


@bp.route("/ringmaster/new", methods=["POST"])
@login_required
def create():
    site = _own_website()
    if site is None:
        flash("Claim your Homestead first.")
        return redirect(url_for("editor.claim"))
    try:
        ring = webrings.create_community(
            site, request.form.get("name", ""), request.form.get("description", "")
        )
    except WebringError as error:
        _fail(error)
        return _back_to_ringmaster()
    flash(f"Webring created: {ring.name}.")
    return _back_to_ringmaster()


@bp.route("/rings/<int:ring_id>/invite", methods=["POST"])
@login_required
def invite(ring_id):
    site = _own_website()
    ring = db.session.get(Webring, ring_id)
    if site is None or ring is None or ring.creator_id != site.id:
        abort(404)
    number = request.form.get("site_number", type=int)
    target = Website.query.filter_by(site_number=number).first() if number else None
    try:
        webrings.invite(ring, site, target, request.form.get("note"))
    except WebringError as error:
        _fail(error)
        return _back_to_ringmaster()
    flash("Invitation sent.")
    return _back_to_ringmaster()


_RESPONSES = {
    "accept": "You have joined the Webring.",
    "decline": "Invitation declined.",
    "leave": "You have left the Webring.",
}


@bp.route("/ringmaster/membership/<int:membership_id>/<any(accept, decline, leave):action>",
          methods=["POST"])
@login_required
def respond(membership_id, action):
    site = _own_website()
    if site is None:
        abort(404)
    try:
        webrings.respond(membership_id, site, action)
    except WebringError as error:
        _fail(error)
        return _back_to_ringmaster()
    flash(_RESPONSES[action])
    return _back_to_ringmaster()


# --- Message board ----------------------------------------------------------

@bp.route("/rings/<int:ring_id>/board", methods=["GET", "POST"])
def board_page(ring_id):
    ring, site = _members_only(ring_id)
    error = None
    status = 200
    if request.method == "POST":
        try:
            board.add_post(ring, site, request.form.get("body", ""))
        except WebringError as exc:
            if exc.status in (403, 404):
                abort(exc.status)
            error, status = exc.message, 400
        else:
            return redirect(url_for("rings.board_page", ring_id=ring.id))
    return render_template(
        "rings/board.html",
        webring=ring, website=site, posts=board.list_posts(ring.id), error=error,
        post_max=webrings.POST_MAX,
    ), status


@bp.route("/rings/<int:ring_id>/board/<int:post_id>/delete", methods=["POST"])
def delete_board_post(ring_id, post_id):
    ring, site = _members_only(ring_id)
    try:
        board.delete_post(post_id, site, ring_id=ring.id)
    except WebringError as error:
        _fail(error)
    return redirect(url_for("rings.board_page", ring_id=ring.id))
