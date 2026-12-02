"""Registration, login and logout."""
import re
from urllib.parse import urljoin, urlparse

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from flask_wtf import FlaskForm
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash
from wtforms import PasswordField, StringField
from wtforms.validators import DataRequired, Length, ValidationError

from ..extensions import db
from ..models import User

bp = Blueprint("auth", __name__)


USERNAME_RE = re.compile(r"^[a-z0-9_-]{3,32}$")
PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128
GENERIC_LOGIN_ERROR = "Invalid username or password."

# Verified against when the username is unknown, so timing does not reveal it.
_DUMMY_HASH = generate_password_hash("cyberstead-dummy-password")


def is_safe_redirect_target(target):
    """True only for same-host http(s) URLs and plain relative paths."""
    if not target or any(c in target for c in "\\\r\n\t"):
        return False
    ref = urlparse(request.host_url)
    test = urlparse(urljoin(request.host_url, target))
    if test.scheme not in ("http", "https") or test.netloc != ref.netloc:
        return False
    # Reject scheme-relative ("//host") and absolute targets even if same host.
    parsed = urlparse(target)
    return not parsed.scheme and not parsed.netloc


class RegistrationForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired()])
    password = PasswordField(
        "Password",
        validators=[
            DataRequired(),
            Length(
                min=PASSWORD_MIN_LENGTH,
                max=PASSWORD_MAX_LENGTH,
                message=f"Password must be {PASSWORD_MIN_LENGTH} to {PASSWORD_MAX_LENGTH} characters.",
            ),
        ],
    )

    def validate_username(self, field):
        name = (field.data or "").strip().lower()
        if not USERNAME_RE.match(name):
            raise ValidationError(
                "Use 3 to 32 characters: letters, digits, underscores or hyphens."
            )
        if User.query.filter_by(username=name).first():
            raise ValidationError("That username is already taken.")


class LoginForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired()])
    password = PasswordField("Password", validators=[DataRequired()])


def _redirect_after_login():
    target = request.args.get("next")
    if target and is_safe_redirect_target(target):
        return redirect(target)
    return redirect(url_for("portal.dashboard"))


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("portal.dashboard"))
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(
            username=form.username.data.strip().lower(),
            password_hash=generate_password_hash(form.password.data),
        )
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            form.username.errors.append("That username is already taken.")
        else:
            login_user(user)
            flash("Welcome to Cyberstead!")
            return _redirect_after_login()
    return render_template("auth/register.html", form=form), (400 if form.errors else 200)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return _redirect_after_login()
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data.strip().lower()).first()
        stored = user.password_hash if user else _DUMMY_HASH
        if check_password_hash(stored, form.password.data) and user:
            login_user(user)
            return _redirect_after_login()
        return render_template("auth/login.html", form=form, login_error=GENERIC_LOGIN_ERROR), 401
    return render_template("auth/login.html", form=form, login_error=None), (400 if form.errors else 200)


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been logged out.")
    return redirect("/")
