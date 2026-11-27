from app.seed import DEMO_EMAIL, DEMO_PASSWORD, seed


def test_seed_creates_usable_demo_account(client):
    seed()
    seed()  # running twice resets instead of duplicating
    r = client.post("/api/auth/login", data={"username": DEMO_EMAIL, "password": DEMO_PASSWORD})
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

    apps = client.get("/api/applications", headers=headers).json()
    assert len(apps) == 11
    stats = client.get("/api/stats", headers=headers).json()
    assert stats["by_status"]["offer"] == 1
    assert stats["funnel"][0]["count"] == 9  # 9 submitted, 2 wishlist
    assert client.get("/api/users/me", headers=headers).json()["has_resume"] is True
