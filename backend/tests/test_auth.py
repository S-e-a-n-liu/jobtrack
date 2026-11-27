from tests.conftest import register_and_login


def test_register_and_login(client):
    headers = register_and_login(client)
    r = client.get("/api/users/me", headers=headers)
    assert r.status_code == 200
    body = r.json()
    assert body["email"] == "sean@example.com"
    assert "hashed_password" not in body
    assert body["has_resume"] is False


def test_email_is_case_insensitive(client):
    register_and_login(client, email="Sean@Example.com")
    r = client.post("/api/auth/login", data={"username": "SEAN@example.com", "password": "password123"})
    assert r.status_code == 200


def test_duplicate_email_rejected(client):
    register_and_login(client)
    r = client.post("/api/auth/register", json={"email": "sean@example.com", "password": "password123"})
    assert r.status_code == 409


def test_short_password_rejected(client):
    r = client.post("/api/auth/register", json={"email": "a@b.com", "password": "short"})
    assert r.status_code == 422


def test_wrong_password(client):
    register_and_login(client)
    r = client.post("/api/auth/login", data={"username": "sean@example.com", "password": "wrong-pass"})
    assert r.status_code == 401


def test_protected_routes_need_token(client):
    assert client.get("/api/applications").status_code == 401
    bad = {"Authorization": "Bearer not-a-real-token"}
    assert client.get("/api/users/me", headers=bad).status_code == 401


def test_update_profile_and_password(client, auth):
    r = client.patch("/api/users/me", json={"full_name": "Shengyu", "email_reminders": False}, headers=auth)
    assert r.json()["full_name"] == "Shengyu"
    assert r.json()["email_reminders"] is False

    r = client.post(
        "/api/users/me/password",
        json={"current_password": "nope-nope", "new_password": "newpassword1"},
        headers=auth,
    )
    assert r.status_code == 400
    r = client.post(
        "/api/users/me/password",
        json={"current_password": "password123", "new_password": "newpassword1"},
        headers=auth,
    )
    assert r.status_code == 204
    r = client.post("/api/auth/login", data={"username": "sean@example.com", "password": "newpassword1"})
    assert r.status_code == 200


def test_resume_roundtrip(client, auth):
    r = client.put("/api/users/me/resume", json={"resume_text": "Python, Django, React"}, headers=auth)
    assert r.status_code == 200
    assert client.get("/api/users/me/resume", headers=auth).json()["resume_text"] == "Python, Django, React"
    assert client.get("/api/users/me", headers=auth).json()["has_resume"] is True


def test_delete_account(client, auth, make_app):
    make_app()
    assert client.delete("/api/users/me", headers=auth).status_code == 204
    assert client.get("/api/users/me", headers=auth).status_code == 401


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}
