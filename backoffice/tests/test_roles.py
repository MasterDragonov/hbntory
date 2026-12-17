from conftest import log_in


def test_logged_out_user_is_sent_to_login(client):
    response = client.get("/stock")
    assert response.status_code == 302          # redirect
    assert "/login" in response.headers["Location"]


def test_staff_can_see_stock_page(client, users, fake_product_api, monkeypatch):
    import stock_views
    monkeypatch.setattr(stock_views, "list_products", lambda: [])   # no Docker needed
    log_in(client, users["staff"])
    assert client.get("/stock").status_code == 200


def test_admin_cannot_see_stock_page(client, users):
    log_in(client, users["admin"])
    assert client.get("/stock").status_code == 403


def test_staff_cannot_see_admin_users(client, users):
    log_in(client, users["staff"])
    assert client.get("/admin/users").status_code == 403


def test_admin_can_see_admin_users(client, users):
    log_in(client, users["admin"])
    assert client.get("/admin/users").status_code == 200
