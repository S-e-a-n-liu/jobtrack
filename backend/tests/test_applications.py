from datetime import date, timedelta

from tests.conftest import register_and_login


def test_create_sets_defaults(make_app):
    app = make_app()
    assert app["status"] == "applied"
    assert app["applied_date"] == date.today().isoformat()
    assert app["follow_up_date"] == (date.today() + timedelta(days=7)).isoformat()
    assert app["status_changes"][0]["to_status"] == "applied"


def test_wishlist_has_no_dates(make_app):
    app = make_app(status="wishlist")
    assert app["applied_date"] is None
    assert app["follow_up_date"] is None


def test_validation(client, auth):
    r = client.post("/api/applications", json={"company": "", "role": "x"}, headers=auth)
    assert r.status_code == 422
    r = client.post(
        "/api/applications",
        json={"company": "A", "role": "B", "salary_min": 90000, "salary_max": 50000},
        headers=auth,
    )
    assert r.status_code == 422
    r = client.post("/api/applications", json={"company": "A", "role": "B", "status": "nope"}, headers=auth)
    assert r.status_code == 422


def test_list_filter_and_search(client, auth, make_app):
    make_app(company="Shopify", role="Backend Intern", location="Toronto, ON")
    make_app(company="Wealthsimple", role="Frontend Dev", status="interview")
    make_app(company="Cohere", role="ML Engineer", status="wishlist")

    all_apps = client.get("/api/applications", headers=auth).json()
    assert len(all_apps) == 3
    interviews = client.get("/api/applications?status=interview", headers=auth).json()
    assert [a["company"] for a in interviews] == ["Wealthsimple"]
    found = client.get("/api/applications?q=toronto", headers=auth).json()
    assert [a["company"] for a in found] == ["Shopify"]


def test_update_status_records_history_and_reschedules(client, auth, make_app):
    app = make_app(follow_up_date="2020-01-01")
    r = client.patch(f"/api/applications/{app['id']}", json={"status": "interview"}, headers=auth)
    body = r.json()
    assert body["status"] == "interview"
    assert body["follow_up_date"] == (date.today() + timedelta(days=7)).isoformat()
    assert [c["to_status"] for c in body["status_changes"]] == ["applied", "interview"]

    r = client.patch(f"/api/applications/{app['id']}", json={"status": "rejected"}, headers=auth)
    assert r.json()["follow_up_date"] is None


def test_update_fields(client, auth, make_app):
    app = make_app(salary_min=50000)
    r = client.patch(f"/api/applications/{app['id']}", json={"salary_max": 40000}, headers=auth)
    assert r.status_code == 422  # conflicts with the existing salary_min
    r = client.patch(
        f"/api/applications/{app['id']}", json={"role": "SWE Intern", "location": "Remote"}, headers=auth
    )
    assert r.json()["role"] == "SWE Intern"
    assert r.json()["company"] == "Shopify"


def test_move_reorders_columns(client, auth, make_app):
    a = make_app(company="A")
    b = make_app(company="B")
    c = make_app(company="C")
    assert [a["position"], b["position"], c["position"]] == [0, 1, 2]

    # Move C to the top of the same column
    client.post(f"/api/applications/{c['id']}/move", json={"status": "applied", "position": 0}, headers=auth)
    order = [x["company"] for x in client.get("/api/applications?status=applied", headers=auth).json()]
    assert order == ["C", "A", "B"]

    # Move A to the interview column; applied column closes the gap
    r = client.post(
        f"/api/applications/{a['id']}/move", json={"status": "interview", "position": 5}, headers=auth
    )
    assert r.json()["status"] == "interview"
    assert r.json()["position"] == 0
    applied = client.get("/api/applications?status=applied", headers=auth).json()
    assert [(x["company"], x["position"]) for x in applied] == [("C", 0), ("B", 1)]


def test_delete(client, auth, make_app):
    app = make_app()
    assert client.delete(f"/api/applications/{app['id']}", headers=auth).status_code == 204
    assert client.get(f"/api/applications/{app['id']}", headers=auth).status_code == 404


def test_users_cannot_see_each_other(client, auth, make_app):
    app = make_app()
    other = register_and_login(client, email="other@example.com")
    assert client.get(f"/api/applications/{app['id']}", headers=other).status_code == 404
    assert (
        client.patch(f"/api/applications/{app['id']}", json={"role": "x"}, headers=other).status_code == 404
    )
    assert client.delete(f"/api/applications/{app['id']}", headers=other).status_code == 404
    assert client.get("/api/applications", headers=other).json() == []


def test_notes(client, auth, make_app):
    app = make_app()
    url = f"/api/applications/{app['id']}/notes"
    n1 = client.post(url, json={"content": "Recruiter call went well"}, headers=auth).json()
    client.post(url, json={"content": "OA scheduled"}, headers=auth)
    notes = client.get(url, headers=auth).json()
    assert len(notes) == 2
    assert client.delete(f"{url}/{n1['id']}", headers=auth).status_code == 204
    assert client.delete(f"{url}/{n1['id']}", headers=auth).status_code == 404
    assert client.post(url, json={"content": ""}, headers=auth).status_code == 422


def test_contacts(client, auth, make_app):
    app = make_app()
    url = f"/api/applications/{app['id']}/contacts"
    c = client.post(
        url, json={"name": "Jane", "title": "Recruiter", "email": "jane@shopify.com"}, headers=auth
    )
    assert c.status_code == 201
    cid = c.json()["id"]
    r = client.patch(f"{url}/{cid}", json={"title": "Senior Recruiter"}, headers=auth)
    assert r.json()["title"] == "Senior Recruiter"
    detail = client.get(f"/api/applications/{app['id']}", headers=auth).json()
    assert detail["contacts"][0]["name"] == "Jane"
    assert client.delete(f"{url}/{cid}", headers=auth).status_code == 204
