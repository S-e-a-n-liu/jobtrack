from datetime import date, timedelta

from app.models import Application
from app.services.reminders import send_due_reminders


def test_stats_empty(client, auth):
    s = client.get("/api/stats", headers=auth).json()
    assert s["total"] == 0
    assert s["response_rate"] == 0
    assert s["stuck_stage"] is None
    assert len(s["per_week"]) == 12


def test_stats_funnel(client, auth, make_app):
    # 4 submitted: one ghosted, one rejected after applying, one reached interview, one offer
    make_app(company="Ghost")
    r = make_app(company="Rej")
    i = make_app(company="Int")
    o = make_app(company="Off")
    make_app(company="Wish", status="wishlist")

    def move(app, *statuses):
        for st in statuses:
            client.patch(f"/api/applications/{app['id']}", json={"status": st}, headers=auth)

    move(r, "rejected")
    move(i, "oa", "interview", "rejected")  # rejected later, but still "reached interview"
    move(o, "interview", "offer")

    s = client.get("/api/stats", headers=auth).json()
    assert s["total"] == 5
    assert s["by_status"]["wishlist"] == 1
    funnel = {f["status"]: f["count"] for f in s["funnel"]}
    assert funnel == {"applied": 4, "oa": 2, "interview": 2, "offer": 1}
    assert s["response_rate"] == 0.75  # 3 of 4 heard back
    assert s["interview_rate"] == 0.5
    assert s["offer_rate"] == 0.25
    assert s["stuck_stage"] == "applied"  # biggest drop: applied -> oa
    assert sum(w["count"] for w in s["per_week"]) == 4


def test_due_reminders_endpoint_snooze_dismiss(client, auth, make_app):
    past = (date.today() - timedelta(days=3)).isoformat()
    due = make_app(company="Due", follow_up_date=past)
    make_app(company="NotYet")
    make_app(company="Done", status="offer")

    reminders = client.get("/api/reminders", headers=auth).json()
    assert [(r["company"], r["days_overdue"]) for r in reminders] == [("Due", 3)]

    r = client.post(f"/api/reminders/{due['id']}/snooze?days=2", headers=auth)
    assert r.json()["follow_up_date"] == (date.today() + timedelta(days=2)).isoformat()
    assert client.get("/api/reminders", headers=auth).json() == []

    client.patch(f"/api/applications/{due['id']}", json={"follow_up_date": past}, headers=auth)
    client.post(f"/api/reminders/{due['id']}/dismiss", headers=auth)
    assert client.get("/api/reminders", headers=auth).json() == []


def test_send_due_reminders_emails_once(client, auth, make_app, db, monkeypatch):
    past = (date.today() - timedelta(days=1)).isoformat()
    make_app(company="A", follow_up_date=past)
    make_app(company="B", follow_up_date=past)

    sent = []
    monkeypatch.setattr(
        "app.services.reminders.send_email", lambda to, subject, body: sent.append((to, body)) or True
    )
    assert send_due_reminders(db) == 2
    assert len(sent) == 1  # one digest per user
    assert "A" in sent[0][1] and "B" in sent[0][1]
    assert send_due_reminders(db) == 0  # not sent twice
    assert all(a.reminder_sent for a in db.query(Application).all())


def test_reminders_respect_email_opt_out(client, auth, make_app, db, monkeypatch):
    client.patch("/api/users/me", json={"email_reminders": False}, headers=auth)
    make_app(follow_up_date=(date.today() - timedelta(days=1)).isoformat())
    sent = []
    monkeypatch.setattr("app.services.reminders.send_email", lambda *a: sent.append(a) or True)
    assert send_due_reminders(db) == 1
    assert sent == []


def test_failed_email_is_retried(client, auth, make_app, db, monkeypatch):
    make_app(follow_up_date=(date.today() - timedelta(days=1)).isoformat())
    monkeypatch.setattr("app.services.reminders.send_email", lambda *a: False)
    assert send_due_reminders(db) == 0
    monkeypatch.setattr("app.services.reminders.send_email", lambda *a: True)
    assert send_due_reminders(db) == 1
