from conftest import register_and_login


def test_register_returns_user_without_password(client):
    res = client.post(
        "/api/auth/register",
        json={"name": "Ann", "email": "Ann@Example.com", "password": "password123"},
    )
    assert res.status_code == 201
    user = res.json()["user"]
    assert user["email"] == "ann@example.com"  # normalised
    assert user["role"] == "user"
    assert "password" not in user and "password" not in res.text


def test_duplicate_email_is_rejected(client):
    body = {"name": "Ann", "email": "ann@example.com", "password": "password123"}
    assert client.post("/api/auth/register", json=body).status_code == 201
    res = client.post("/api/auth/register", json={**body, "email": "ANN@example.com"})
    assert res.status_code == 409


def test_short_password_and_bad_email_are_rejected(client):
    assert client.post("/api/auth/register", json={"name": "A", "email": "a@b.co", "password": "short"}).status_code == 422
    assert client.post("/api/auth/register", json={"name": "A", "email": "nope", "password": "password123"}).status_code == 422


def test_admin_email_gets_admin_role(client):
    user = register_and_login(client, email="admin@example.com")
    assert user["role"] == "admin"


def test_login_sets_httponly_cookie(client):
    client.post("/api/auth/register", json={"name": "A", "email": "a@b.co", "password": "password123"})
    res = client.post("/api/auth/login", json={"email": "a@b.co", "password": "password123"})
    assert res.status_code == 200
    cookie = res.headers["set-cookie"].lower()
    assert "access_token=" in cookie and "httponly" in cookie and "samesite=lax" in cookie
    assert "access_token" not in res.json()  # token is not exposed to JavaScript


def test_wrong_password_and_unknown_email_look_identical(client):
    client.post("/api/auth/register", json={"name": "A", "email": "a@b.co", "password": "password123"})
    wrong = client.post("/api/auth/login", json={"email": "a@b.co", "password": "bad-password"})
    unknown = client.post("/api/auth/login", json={"email": "x@b.co", "password": "password123"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_me_requires_a_valid_token(client):
    assert client.get("/api/auth/me").status_code == 401
    client.cookies.set("access_token", "not.a.token")
    res = client.get("/api/auth/me")
    assert res.status_code == 401 and res.json()["detail"] == "Invalid token"


def test_me_returns_logged_in_user_and_logout_clears_session(client):
    register_and_login(client)
    assert client.get("/api/auth/me").json()["user"]["email"] == "user@example.com"
    assert client.post("/api/auth/logout").status_code == 200
    client.cookies.clear()
    assert client.get("/api/auth/me").status_code == 401
