from flask import Blueprint, render_template, request, redirect
from auth import admin_required
from extensions import db
from models import User, Branch, ROLE_COMMON, ROLE_ADMIN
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
                password_hash=generate_password_hash(password, method="pbkdf2:sha256"),
                role=ROLE_COMMON,          # admin can only create common users
                branch_id=branch_id,
            )
            db.session.add(user)
            db.session.commit()
            return redirect("/admin/users")

    return render_template("user_form.html", branches=branches, error=error)


@admin_bp.route("/users/<int:user_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_user(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        return "User not found", 404
    if user.role == ROLE_ADMIN:
        return "The admin account can't be edited here", 403
    if not user.is_active:
        return "Deactivated users can't be changed", 403

    branches = db.session.execute(db.select(Branch).order_by(Branch.name)).scalars().all()
    error = None

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        branch_id = request.form.get("branch_id", type=int)

        # is the new name taken by SOMEONE ELSE?
        taken = db.session.execute(
            db.select(User).filter(User.username == username, User.id != user.id)
        ).scalar()

        if not username or not branch_id:
            error = "All fields are required."
        elif taken:
            error = "That username is already taken."
        elif db.session.get(Branch, branch_id) is None:
            error = "That branch does not exist."
        else:
            user.username = username
            user.branch_id = branch_id     # reassign branch; stock rows stay with the branch
            db.session.commit()
            return redirect("/admin/users")

    return render_template("user_edit.html", user=user, branches=branches, error=error)

@admin_bp.route("/users/<int:user_id>/password", methods=["GET", "POST"])
@admin_required
def reset_password(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        return "User not found", 404
    if user.role == ROLE_ADMIN:
        return "The admin password is set in .env, not here", 403
    if not user.is_active:
        return "Deactivated users can't be changed", 403

    error = None
    if request.method == "POST":
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")

        if not password:
            error = "Password is required."
        elif password != confirm:
            error = "Passwords don't match."
        else:
            user.password_hash = generate_password_hash(password, method="pbkdf2:sha256")
            db.session.commit()
            return redirect("/admin/users")

    return render_template("user_password.html", user=user, error=error)

@admin_bp.route("/users/<int:user_id>/deactivate", methods=["POST"])
@admin_required
def deactivate_user(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        return "User not found", 404
    if user.role == ROLE_ADMIN:
        return "The admin account can't be deactivated", 403

    # SOFT delete: keep the row (history stays intact), just switch it off
    user.is_active = False
    db.session.commit()
    return redirect("/admin/users")