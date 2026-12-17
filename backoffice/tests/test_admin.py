from conftest import log_in
from extensions import db
from models import User


def find_user(username):
    return db.session.execute(db.select(User).filter_by(username=username)).scalar()


def test_admin_can_create_user(client, users):
    log_in(client, users["admin"])
    response = client.post("/admin/users/new", data={
        "username": "newbie", "password": "pw", "branch_id": 1,
    })
    assert response.status_code == 302              # redirected back to list
    assert find_user("newbie") is not None


def test_duplicate_username_is_rejected(client, users):
    log_in(client, users["admin"])
    response = client.post("/admin/users/new", data={
        "username": "staff", "password": "pw", "branch_id": 1,   # "staff" already exists
    })
    assert response.status_code == 200              # form shown again with error
    assert b"already taken" in response.data


def test_admin_can_deactivate_user(client, users):
    log_in(client, users["admin"])
    client.post(f"/admin/users/{users['staff']}/deactivate")
    assert db.session.get(User, users["staff"]).is_active is False


def test_admin_cannot_deactivate_admin(client, users):
    log_in(client, users["admin"])
    response = client.post(f"/admin/users/{users['admin']}/deactivate")
    assert response.status_code == 403


def test_deactivated_user_is_logged_out(client, users):
    user = db.session.get(User, users["staff"])
    user.is_active = False
    db.session.commit()
    log_in(client, users["staff"])
    assert client.get("/stock").status_code == 302   # bounced to login