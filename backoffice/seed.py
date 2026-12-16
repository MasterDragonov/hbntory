"""Run from backoffice/ with the repo .env loaded:  python seed.py
Idempotent: running it twice creates no duplicates.
"""
import os

from sqlalchemy import select
from werkzeug.security import generate_password_hash

from app import app
from extensions import db
from models import ROLE_ADMIN, ROLE_COMMON, Branch, Stock, User

HASH_METHOD = "pbkdf2:sha256"

# (branch, SKU, quantity). SKUs are real ones from the Product API.
# HB-OLD-1301 is discontinued; HB-MON-2102 at 0 tests the "empty stock" case.
STOCK = [
    ("Richmond", "HB-LAP-1001", 10),
    ("Richmond", "HB-MON-2101", 4),
    ("Melbourne CBD", "HB-MON-2101", 7),
    ("Melbourne CBD", "HB-SWT-6201", 3),
    ("St Kilda", "HB-OLD-1301", 2),
    ("St Kilda", "HB-MON-2102", 0),
]

with app.app_context():
    db.create_all()

    branches = {}
    for name in ("Melbourne CBD", "Richmond", "St Kilda"):
        branch = db.session.scalar(select(Branch).where(Branch.name == name))
        if branch is None:
            branch = Branch(name=name)
            db.session.add(branch)
        branches[name] = branch
    db.session.flush()  # assigns ids

    def ensure_user(username, password, role, branch=None):
        if db.session.scalar(select(User).where(User.username == username)) is None:
            db.session.add(User(
                username=username,
                password_hash=generate_password_hash(password, method=HASH_METHOD),
                role=role,
                branch_id=branch.id if branch else None,
                is_active=True,
            ))

    ensure_user("admin", os.environ["ADMIN_PASSWORD"], ROLE_ADMIN)
    # DEV-ONLY demo accounts
    ensure_user("richmond_staff", "normaluser", ROLE_COMMON, branches["Richmond"])
    ensure_user("cbd_staff", "cbd-dev-pass", ROLE_COMMON, branches["Melbourne CBD"])

    for branch_name, sku, qty in STOCK:
        branch = branches[branch_name]
        exists = db.session.scalar(select(Stock).where(
            Stock.branch_id == branch.id, Stock.product_sku == sku))
        if exists is None:
            db.session.add(Stock(branch_id=branch.id, product_sku=sku, quantity=qty))

    db.session.commit()
    print("Seeded:", Branch.query.count(), "branches,", User.query.count(),
          "users,", Stock.query.count(), "stock rows")
