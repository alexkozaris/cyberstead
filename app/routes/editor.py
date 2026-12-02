"""Homestead claim flow and editor (owner only).

Every route works on ``current_user.website``; there is no website id in the
URL, so a Webmaster can only ever reach their own Homestead. Anonymous users
are sent to the login page.
"""
from flask import (
    Blueprint, flash, make_response, redirect, render_template, request, url_for,
)
from flask_login import current_user, login_required
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import Website, generate_site_number
from ..neighbourhoods import NEIGHBOURHOODS, is_valid_key
from ..services import content, customisation, publishing

bp = Blueprint("editor", __name__, url_prefix="/homestead")

_MAX_CLAIM_ATTEMPTS = 5


def _claim_website(user, category):
    """Create the user's Homestead, retrying if a site number race occurs."""
    for _ in range(_MAX_CLAIM_ATTEMPTS):
        website = Website(
            owner_id=user.id,
            site_number=generate_site_number(),
            title="",
            content_md="",
            customisation=customisation.default_customisation(),
            category=category,
            tags=[],
        )
        db.session.add(website)
        try:
            db.session.commit()
            return website
        except IntegrityError:
            db.session.rollback()
            if Website.query.filter_by(owner_id=user.id).first():
                return None  # Lost a race with ourselves; already claimed.
    raise RuntimeError("Could not allocate a site number")


def _form_customisation():
    """Build a customisation dict from the submitted form (unvalidated)."""
    form = request.form
    data = {
        "background": form.get("background", ""),
        "font": form.get("font", ""),
        "banner": form.get("banner", ""),
        "divider": form.get("divider", ""),
        "counter": form.get("counter", ""),
        "decorations": form.getlist("decorations"),
        "badges": form.getlist("badges"),
        "marquee": form.get("marquee", ""),
        "webring_panel": form.get("webring_panel") == "on",
        "guestbook": form.get("guestbook") == "on",
        "colours": {
            key: form.get(f"colour_{key}", "") for key in customisation.COLOUR_KEYS
        },
    }
    return data


def _render_editor(website, title, content_md, custom, errors=None, status=200):
    return (
        render_template(
            "editor/edit.html",
            website=website,
            title=title,
            content_md=content_md,
            custom=custom,
            errors=errors or {},
            options=customisation.OPTIONS,
            palettes=customisation.PALETTES,
            colour_keys=customisation.COLOUR_KEYS,
            catalogue=customisation.catalogue(),
            limits=customisation.catalogue()["limits"],
        ),
        status,
    )


def _own_website_or_claim():
    """Return the owner's Homestead, or None if they have not claimed one."""
    return current_user.website


@bp.route("/claim", methods=["GET", "POST"])
@login_required
def claim():
    if current_user.website:
        return redirect(url_for("editor.edit"))
    if request.method == "POST":
        choice = request.form.get("neighbourhood", "")
        if not is_valid_key(choice):
            message = ("Please choose a Neighbourhood for your Homestead."
                       if not choice else "That is not one of our Neighbourhoods.")
            return render_template(
                "editor/claim.html", neighbourhoods=NEIGHBOURHOODS,
                selected="", errors={"neighbourhood": message},
            ), 400
        if _claim_website(current_user, choice) is not None:
            flash("Congratulations! You have claimed your Homestead.")
        return redirect(url_for("editor.edit"))
    return render_template(
        "editor/claim.html", neighbourhoods=NEIGHBOURHOODS, selected="", errors={},
    )


@bp.route("/edit")
@login_required
def edit():
    website = _own_website_or_claim()
    if website is None:
        return redirect(url_for("editor.claim"))
    return _render_editor(
        website, website.title, website.content_md,
        customisation.validate(website.customisation)[0],
    )


def _save_from_form(website):
    """Save the submitted draft. Returns ``(ok, rendered_error_response)``."""
    title = request.form.get("title", "")
    content_md = request.form.get("content_md", "")
    custom = _form_customisation()
    result = publishing.save_draft(website, title, content_md, custom)
    if result.ok:
        return True, None
    return False, _render_editor(website, title, content_md, custom, result.errors, 400)


@bp.route("/preview", methods=["GET", "POST"])
@login_required
def preview():
    """Render the owner's draft through the public template. Persists nothing.

    GET shows the saved draft. POST shows the submitted (unsaved) form values,
    validated exactly as a save would be; the CSRF token is checked by CSRFProtect.
    """
    website = _own_website_or_claim()
    if website is None:
        return redirect(url_for("editor.claim"))

    if request.method == "POST":
        title = request.form.get("title", "")
        content_md = request.form.get("content_md", "")
        theme, errors = customisation.validate(_form_customisation())
    else:
        title = website.title
        content_md = website.content_md
        theme, errors = customisation.validate(website.customisation or {})

    if errors:
        # Preview what is valid; the editor shows the field errors on save.
        theme = customisation.default_customisation()
        status = 400 if request.method == "POST" else 200
    else:
        status = 200

    response = make_response(
        render_template(
            "homestead/page.html",
            site=website,
            title=title or "Untitled Homestead",
            content_html=content.render_markdown(content_md),
            theme=theme,
            font_css=customisation.font_stack(theme["font"]),
            visitor_count=website.visitor_count,
            ring=None,
        ),
        status,
    )
    response.headers["Cache-Control"] = "no-store"
    return response


@bp.route("/save", methods=["POST"])
@login_required
def save():
    website = _own_website_or_claim()
    if website is None:
        return redirect(url_for("editor.claim"))
    ok, error_response = _save_from_form(website)
    if not ok:
        return error_response
    flash("Draft saved. Your public page has not changed.")
    return redirect(url_for("editor.edit"))


@bp.route("/publish", methods=["POST"])
@login_required
def publish():
    website = _own_website_or_claim()
    if website is None:
        return redirect(url_for("editor.claim"))
    ok, error_response = _save_from_form(website)
    if not ok:
        return error_response
    result = publishing.publish(website)
    if not result.ok:
        return _render_editor(
            website, website.title, website.content_md,
            customisation.validate(website.customisation)[0], result.errors, 400,
        )
    flash("Published! Your Homestead is live.")
    return redirect(url_for("editor.edit"))


@bp.route("/reclassify", methods=["POST"])
@login_required
def reclassify():
    website = _own_website_or_claim()
    if website is None:
        return redirect(url_for("editor.claim"))
    if not website.is_published:
        flash("Publish your Homestead before asking the directory to look again.")
    elif publishing.reclassify(website):
        flash("The directory has found your shared interests.")
    else:
        flash("The directory could not look for shared interests just now. Try again later.")
    return redirect(url_for("editor.edit"))


@bp.route("/unpublish", methods=["POST"])
@login_required
def unpublish():
    website = _own_website_or_claim()
    if website is None:
        return redirect(url_for("editor.claim"))
    result = publishing.unpublish(website)
    flash("Your Homestead is now hidden." if result.was_published
          else "Your Homestead was not published.")
    return redirect(url_for("editor.edit"))
