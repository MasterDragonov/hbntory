from flask import Blueprint, render_template, request, session, redirect, url_for
from werkzeug.security import check_password_hash
from models import User
from functools import wraps

def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        # user must be logged in
        if "user_id" not in session:
            return redirect(url_for("auth.login"))
        # if passed, run the real page
        return view(*args, **kwargs)
    return wrapper

def admin_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        # user must be logged in
        if "user_id" not in session:
            return redirect(url_for("auth.login"))

        # user must be an admin
        if session.get("role") != "admin":
            return "Forbidden", 403
        # if passed, run real page
        return view(*args, **kwargs) 
    return wrapper

auth_bp = Blueprint("auth", __name__)

# Webpage for backoffice login
@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    # Read the form that was sent
    if request.method == 'POST':
        username = request.form["username"]
        password = request.form["password"]

        # Find user with respective username, if there isn't one it is None
        user = User.query.filter_by(username=username).first()

        # remember the logged-in user in a signed session cookie
        # so pages know later who they are and their role
        session["user_id"] = user.id
        session["role"] = user.role
        # saves logged-in users branch in the session so later pages can read it
        session["branch_id"] = user.branch_id 

        # If user exists, not soft-deleted and password matches
        if user and user.is_active and check_password_hash(user.password_hash, password):
            return redirect("/")

        # Any other scenario
        return render_template("login.html", error = "Wrong username or password.")

    # Show empty form
    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.clear() # user no longer logged in
    return redirect(url_for("auth.login")) # send user back to login
