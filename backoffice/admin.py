from flask import Blueprint, render_template, request, redirect
from auth import admin_required
from extensions import db
from models import User, Branch, ROLE_COMMON
from werkzeug.security import generate_password_hash

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/users")
@admin_required
def list_users():
    users = db.session.execute(db.select(User).order_by(User.id)).scalars().all()
    # lookup dictionary: branch id -> branch name
    branches = {}
    for branch in db.session.execute(db.select(Branch)).scalars():
        branches[branch.id] = branch.name

    return render_template("users.html", users=users, branches=branches)

@admin_bp.route("/users/new", methods=["GET", "POST"])
@admin_required
def create_user():
    branches = db.session.execute(db.select(Branch).order_by(Branch.name)).scalars().all()
    error = None

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        branch_id = request.form.get("branch_id", type=int)

        # validation
        if not username or not password or not branch_id:
            error = "All fields are required."
        elif db.session.execute(db.select(User).filter_by(username=username)).scalar():
            error = "That username is already taken."
        elif db.session.get(Branch, branch_id) is None:
            error = "That branch does not exist."
        else:
            user = User(
                username=username,
                password_hash=generate_password_hash(password),
                role=ROLE_COMMON,          # admin can only create common users
                branch_id=branch_id,
            )
            db.session.add(user)
            db.session.commit()
            return redirect("/admin/users")

    return render_template("user_form.html", branches=branches, error=error)
