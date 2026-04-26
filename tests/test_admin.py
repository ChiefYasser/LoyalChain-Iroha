def test_admin_dashboard_accessible(admin_client):
    response = admin_client.get("/admin/")
    assert response.status_code == 200
    assert b"System Dashboard" in response.data


def test_admin_users_page(admin_client):
    response = admin_client.get("/admin/users")
    assert response.status_code == 200
    assert b"User Management" in response.data


def test_customer_cannot_access_admin(auth_client):
    response = auth_client.get("/admin/", follow_redirects=True)
    assert response.status_code == 403 or b"Sign" in response.data


def test_admin_transactions_page(admin_client):
    response = admin_client.get("/admin/transactions")
    assert response.status_code == 200
    assert b"Transaction Explorer" in response.data


def test_admin_export_csv(admin_client):
    response = admin_client.get("/admin/export/transactions")
    assert response.status_code == 200
    assert response.content_type == "text/csv; charset=utf-8"
