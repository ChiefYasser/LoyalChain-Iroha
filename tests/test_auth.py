from unittest.mock import patch


def test_login_page_loads(client):
    response = client.get("/auth/login")
    assert response.status_code == 200
    assert b"Sign in" in response.data or b"Sign In" in response.data


def test_register_page_loads(client):
    response = client.get("/auth/register")
    assert response.status_code == 200
    assert b"Create" in response.data


def test_login_with_valid_credentials(client, customer_user):
    response = client.post("/auth/login", data={
        "username": "alice",
        "password": "password123",
    }, follow_redirects=True)
    assert response.status_code == 200


def test_login_with_invalid_password(client, customer_user):
    response = client.post("/auth/login", data={
        "username": "alice",
        "password": "wrongpass",
    }, follow_redirects=True)
    assert b"Invalid" in response.data


@patch("app.auth.routes.iroha")
def test_register_new_user(mock_iroha, client, db):
    mock_iroha.create_user.return_value = ("newuser@test", "privkey", "pubkey")
    response = client.post("/auth/register", data={
        "username": "newuser",
        "email": "new@test.local",
        "password": "password123",
        "confirm_password": "password123",
        "role": "customer",
    }, follow_redirects=True)
    assert response.status_code == 200
    mock_iroha.create_user.assert_called_once_with("newuser")


def test_logout(auth_client):
    response = auth_client.get("/auth/logout", follow_redirects=True)
    assert response.status_code == 200


def test_protected_route_requires_login(client):
    response = client.get("/dashboard", follow_redirects=True)
    assert b"Sign" in response.data  # redirected to login
