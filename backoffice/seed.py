from werkzeug.security import generate_password_hash
from app import app
from extensions import db
from models import Branch, User

with app.app_context():
    # This if statement creates these branches if None are returned by Branch.query
    if Branch.query.first() is None:
        db.session.add(Branch(name="Melbourne CBD"))
        db.session.add(Branch(name="Richmond"))
        db.session.add(Branch(name="St Kilda"))

    # Creates a user named admin if None is returned by User.query
    if User.query.filter_by(username="admin").first() is None:
        admin = User(
            username="admin",
            password_hash=generate_password_hash("test123", method="pbkdf2:sha256"),
            role="admin",
            branch_id=None,
        )
        db.session.add(admin)

    # Create a normal staff user from Richmond branch
    if User.query.filter_by(username="richmond_staff").first() is None:
        branch = Branch.query.filter_by(name="Richmond").first()
        normal_user = User(
            username = "richmond_staff",
            password_hash = generate_password_hash("normaluser", method="pbkdf2:sha256"),
            role = "user",
            branch_id = branch.id
        )
        db.session.add(normal_user)

    db.session.commit()
    print("Seeded:", Branch.query.count(), "branches,", User.query.count(), "users")