"""Test autentikasi: register, login, me, token, dan alias legacy."""

API = "/api/v1"


def test_register_login_me(client):
    r = client.post(f"{API}/auth/register", json={"username": "tester_auth", "password": "rahasia123"})
    assert r.status_code == 200
    assert r.json()["message"] == "User registered successfully"

    r = client.post(f"{API}/auth/login", json={"username": "tester_auth", "password": "rahasia123"})
    assert r.status_code == 200
    body = r.json()
    assert body["token_type"] == "bearer"
    assert body["username"] == "tester_auth"
    token = body["access_token"]

    r = client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json() == {"username": "tester_auth"}


def test_register_duplicate_username(client):
    r = client.post(f"{API}/auth/register", json={"username": "tester_auth", "password": "rahasia123"})
    assert r.status_code == 400
    assert r.json()["detail"] == "Username already exists"


def test_register_short_password(client):
    r = client.post(f"{API}/auth/register", json={"username": "tester_short", "password": "123"})
    assert r.status_code == 400
    assert r.json()["detail"] == "Password must be at least 6 characters"


def test_login_wrong_password(client):
    r = client.post(f"{API}/auth/login", json={"username": "tester_auth", "password": "salah"})
    assert r.status_code == 401
    assert r.json()["detail"] == "Invalid username or password"


def test_login_unknown_user(client):
    r = client.post(f"{API}/auth/login", json={"username": "tidak_ada", "password": "rahasia123"})
    assert r.status_code == 401


def test_me_requires_valid_token(client):
    assert client.get(f"{API}/auth/me").status_code == 401
    assert client.get(f"{API}/auth/me", headers={"Authorization": "Basic abc"}).status_code == 401
    assert client.get(f"{API}/auth/me", headers={"Authorization": "Bearer token-palsu"}).status_code == 401


def test_me_rejects_tampered_token(client):
    r = client.post(f"{API}/auth/login", json={"username": "tester_auth", "password": "rahasia123"})
    token = r.json()["access_token"]
    tampered = token[:-4] + ("AAAA" if not token.endswith("AAAA") else "BBBB")
    r = client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {tampered}"})
    assert r.status_code == 401


def test_legacy_alias_auth(client):
    r = client.post("/api/auth/login", json={"username": "tester_auth", "password": "rahasia123"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json() == {"username": "tester_auth"}
