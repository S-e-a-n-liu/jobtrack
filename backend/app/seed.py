"""Fill the database with a demo account so you can explore the app right away.

    python -m app.seed          (or: docker compose exec backend python -m app.seed)

Login: demo@jobtrack.dev / demo12345
Running it again resets the demo account.
"""

from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import select

from app.db import SessionLocal
from app.models import Application, Contact, Note, StatusChange, User
from app.security import hash_password

DEMO_EMAIL = "demo@jobtrack.dev"
DEMO_PASSWORD = "demo12345"

RESUME = """Alex Chen, Computer Science student
Skills: Python, Java, JavaScript, TypeScript, SQL, Django, FastAPI, React,
PostgreSQL, Redis, Docker, Git, Linux

Experience
- Software Intern, CRM company: wrote Groovy scripts and built SAP integrations for lead-to-cash pipelines
- Software Intern, power company: automated device provisioning with Python and Bash on Linux

Projects
- Redis clone in Python: TCP server, RESP protocol, key expiry
- LLM coding agent in Python using tool calling
- JobTrack: FastAPI + React job tracker with GitHub Actions CI
"""

# (company, role, location, salary range, path through statuses, days ago applied)
APPS = [
    (
        "Shopify",
        "Backend Developer Intern",
        "Toronto, ON",
        (70000, 90000),
        ["applied", "oa", "interview"],
        20,
    ),
    (
        "Wealthsimple",
        "Software Engineer Intern",
        "Toronto, ON",
        (75000, 95000),
        ["applied", "interview", "offer"],
        45,
    ),
    ("Cohere", "ML Engineering Intern", "Toronto, ON", None, ["applied", "oa", "rejected"], 35),
    ("RBC", "Software Developer Co-op", "Toronto, ON", (55000, 65000), ["applied"], 12),
    ("Ubisoft", "Tools Programmer Intern", "Montreal, QC", None, ["applied", "rejected"], 30),
    ("Amazon", "SDE Intern", "Vancouver, BC", (90000, 110000), ["applied", "oa"], 9),
    ("Hootsuite", "Full Stack Intern", "Vancouver, BC", None, ["applied"], 3),
    ("OpenText", "Software Engineer Co-op", "Waterloo, ON", (55000, 70000), ["applied"], 25),
    ("Faire", "Backend Intern", "Remote", None, ["applied", "rejected"], 50),
    ("Stripe", "Software Engineer Intern", "Toronto, ON", (95000, 120000), ["wishlist"], 0),
    ("Databricks", "Software Engineer Intern", "Remote", None, ["wishlist"], 0),
]

JD = """We're looking for a backend intern to build APIs in Python (FastAPI or Django)
on PostgreSQL. You'll containerize services with Docker, deploy to AWS, and keep
our CI/CD pipelines (GitHub Actions) green. Bonus: React, Kafka, Kubernetes."""


def _at(d: date) -> datetime:
    return datetime.combine(d, time(10, 0), tzinfo=UTC)


def seed() -> None:
    today = date.today()
    with SessionLocal() as db:
        old = db.scalar(select(User).where(User.email == DEMO_EMAIL))
        if old:
            db.delete(old)
            db.flush()

        user = User(
            email=DEMO_EMAIL,
            hashed_password=hash_password(DEMO_PASSWORD),
            full_name="Demo Student",
            resume_text=RESUME,
        )
        db.add(user)
        db.flush()

        positions: dict[str, int] = {}
        for company, role, location, salary, path, ago in APPS:
            applied = today - timedelta(days=ago) if path[0] != "wishlist" else None
            status = path[-1]
            app = Application(
                user_id=user.id,
                company=company,
                role=role,
                location=location,
                salary_min=salary[0] if salary else None,
                salary_max=salary[1] if salary else None,
                url=f"https://careers.{company.lower()}.example/jobs/123",
                job_description=JD,
                status=status,
                position=positions.get(status, 0),
                applied_date=applied,
                created_at=_at(applied or today),
            )
            positions[status] = app.position + 1
            if status in ("applied", "oa", "interview") and applied:
                # Some follow-ups are already due so the reminders banner has something to show.
                app.follow_up_date = applied + timedelta(days=7 + 2 * len(path))
            db.add(app)
            db.flush()

            step = max(1, ago // max(1, len(path)))
            prev = None
            for i, st in enumerate(path):
                when = (applied or today) + timedelta(days=i * step)
                db.add(
                    StatusChange(application_id=app.id, from_status=prev, to_status=st, changed_at=_at(when))
                )
                prev = st

        shopify = db.scalar(
            select(Application).where(Application.user_id == user.id, Application.company == "Shopify")
        )
        db.add_all(
            [
                Note(
                    application_id=shopify.id,
                    content="OA: 2 LeetCode mediums (graphs + sliding window). Felt OK.",
                ),
                Note(
                    application_id=shopify.id,
                    content="Recruiter said interviews are 2 rounds: technical + behavioural.",
                ),
                Contact(
                    application_id=shopify.id,
                    name="Jane Doe",
                    title="University Recruiter",
                    email="jane.doe@example.com",
                ),
            ]
        )
        db.commit()
    print(f"Seeded demo account: {DEMO_EMAIL} / {DEMO_PASSWORD}")


if __name__ == "__main__":
    seed()
