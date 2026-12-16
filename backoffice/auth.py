"""Authentication + backend authorization.

The session cookie stores ONLY user_id. The user (role, branch, active flag) is
reloaded from the DB on every request, so soft-deleting a user or changing their
role/branch takes effect immediately, not at next login.
"""
from functools import wraps

from flask import (Blueprint, abort, g, redirect, render_template, request,
                   session, url_for)
from werkzeug.security import check_password_hash

from extensions import db
from models import ROLE_ADMIN, ROLE_COMMON, User

auth_bp = Blueprint("auth", __name__)


def load_current_user():
    user_id = session.get("user_id")
    if user_id is None:
        return None
    user = db.session.get(User, user_id)
    if user is None or not user.is_active:
        session.clear()          # deleted/disabled mid-session: end it now
        return None
    return user


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        user = load_current_user()
        if user is None:
            return redirect(url_for("auth.login"))
        g.user = user
        return view(*args, **kwargs)
    return wrapper


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapper(*args, **kwargs):
        if g.user.role != ROLE_ADMIN:
            abort(403)
        return view(*args, **kwargs)
    return wrapper


def common_required(view):
    """Stock routes. The admin must NOT manage stock, so the admin gets 403."""
    @wraps(view)
    @login_required
    def wrapper(*args, **kwargs):
        if g.user.role != ROLE_COMMON:
            abort(403)
        return view(*args, **kwargs)
    return wrapper


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()

        # Verify FIRST. Only after that touch the session.
        if user and user.is_active and check_password_hash(user.password_hash, password):
            session.clear()
            session["user_id"] = user.id
            return redirect("/")

        return render_template("login.html", error="Wrong username or password."), 401

    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
