# conftest.py = shared setup that pytest runs before your tests
import os
import sys

# use a throwaway in-memory database, NOT your real one
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["SESSION_SECRET"] = "test-secret"

# let tests import app.py, stock.py etc. from the backoffice folder
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pytest
from app import app as flask_app
from extensions import db
from models import Branch, User, ROLE_ADMIN, ROLE_COMMON
from werkzeug.security import generate_password_hash


@pytest.fixture
def app():
    flask_app.config["TESTING"] = True
    with flask_app.app_context():
        db.drop_all()
        db.create_all()
        db.session.add(Branch(name="Test Branch"))
        db.session.commit()
        yield flask_app
        db.session.remove()


@pytest.fixture
def fake_product_api(monkeypatch):
    # pretend every SKU exists, so tests don't need Docker running
    import stock
    monkeypatch.setattr(stock, "product_exists", lambda sku: True)

@pytest.fixture
def client(app):
    # a fake browser that can visit your routes
    return app.test_client()


@pytest.fixture
def users(app):
    admin = User(username="admin", password_hash=generate_password_hash("x"),
                 role=ROLE_ADMIN, branch_id=None)
    staff = User(username="staff", password_hash=generate_password_hash("x"),
                 role=ROLE_COMMON, branch_id=1)
    db.session.add_all([admin, staff])
    db.session.commit()
    return {"admin": admin.id, "staff": staff.id}


def log_in(client, user_id):
    # skip the login form: put user_id straight into the session cookie
    with client.session_transaction() as sess:
        sess["user_id"] = user_id