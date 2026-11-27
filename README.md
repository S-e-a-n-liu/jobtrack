# JobTrack

A full-stack job application tracker with drag-and-drop Kanban, follow-up reminders, stats, and AI resume matching.

**Stack:** FastAPI · PostgreSQL · SQLAlchemy · Alembic · React · TypeScript · TanStack Query · Recharts · Docker · GitHub Actions

![Board](docs/board.png)

## Features

| Feature | What it does |
|---|---|
| **Accounts** | Sign up / log in with JWT auth. Passwords are bcrypt-hashed. Each user only ever sees their own data. |
| **Kanban board** | Wishlist → Applied → OA → Interview → Offer / Rejected. Drag cards between columns; the order is saved. |
| **Applications** | Company, role, location, salary range, link, job description, dates. Search across them. |
| **Notes & contacts** | Per-application notes (interview questions, call notes) and recruiter contacts. |
| **Status history** | Every status change is recorded and shown as a timeline. |
| **Follow-up reminders** | Applying auto-schedules a follow-up 7 days later. Due follow-ups show on the board, and a background job emails you one digest. Snooze or dismiss. |
| **Stats** | Applications per week, funnel, response / interview / offer rates, and the stage where you get stuck most, with advice. |
| **AI: match score** | Compares your resume to a job description: score out of 100, matched and missing skills. |
| **AI: tailored bullets** | Rewrites your resume bullets for a specific job. |
| **AI: auto-fill** | Paste a job link or posting text, and company / role / location / description fill themselves in. |

**AI is optional.** With no API key, a built-in keyword matcher does the scoring and parsing, so everything works offline. Add any OpenAI-compatible key (OpenAI, DeepSeek, Groq, local Ollama) for real LLM output.

| Detail page | Stats |
|---|---|
| ![Detail](docs/detail.png) | ![Stats](docs/stats.png) |

---

## Quick start (Docker, about 2 minutes)

You only need [Docker Desktop](https://www.docker.com/products/docker-desktop/).

```bash
cp .env.example .env              # optional: add LLM_API_KEY here
docker compose up --build
```

| URL | What |
|---|---|
| http://localhost:3000 | The app |
| http://localhost:8000/docs | Interactive API docs (try every endpoint) |
| http://localhost:8025 | Mailpit inbox: reminder emails land here |

Load the demo account (11 sample applications) with:

```bash
docker compose exec backend python -m app.seed
# then log in as  demo@jobtrack.dev / demo12345
```

Stop with `Ctrl+C`. Run `docker compose down -v` to also wipe the database.

## Local development (without Docker for the app)

This gives you hot reload. You still need Postgres; the easiest way is `docker compose up db mailpit`.

**Backend** (Python 3.12+):

```bash
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp ../.env.example .env                                  # optional
alembic upgrade head                                     # create tables
python -m app.seed                                       # optional demo data
uvicorn app.main:app --reload                            # http://localhost:8000/docs
```

**Frontend** (Node 20+), in a second terminal:

```bash
cd frontend
npm install
npm run dev                                              # http://localhost:5173
```

Vite forwards `/api/*` to the backend on port 8000, so there's no CORS setup to do.

## Tests & checks

```bash
# backend (needs Postgres running; uses a separate jobtrack_test database)
cd backend
createdb -h localhost -U jobtrack jobtrack_test   # once (or: docker compose exec db createdb -U jobtrack jobtrack_test)
ruff check . && ruff format --check .
pytest --cov

# frontend
cd frontend
npm run lint && npm run typecheck && npm test && npm run build
```

There are 40 backend tests (about 92% coverage) and 14 frontend tests.

## CI (GitHub Actions)

`.github/workflows/ci.yml` runs on every push and PR:

```
backend  ─┐   ruff lint/format · alembic upgrade + "alembic check" · pytest against a real Postgres (coverage ≥ 85%)
          ├─> docker: build both images · boot the whole stack · smoke test register → login → create via nginx
frontend ─┘   oxlint · tsc type check · vitest · production build
```

Push this repo to GitHub and open the **Actions** tab to see it run.

---

## How it's built

```
jobtrack/
├── backend/
│   ├── app/
│   │   ├── main.py            # creates the FastAPI app, mounts routers, starts the reminder job
│   │   ├── config.py          # all settings, from env vars
│   │   ├── db.py              # SQLAlchemy engine + session-per-request
│   │   ├── models.py          # database tables
│   │   ├── schemas.py         # API request/response shapes (Pydantic)
│   │   ├── security.py        # bcrypt hashing + JWT
│   │   ├── deps.py            # get_current_user, ownership checks
│   │   ├── routers/           # HTTP endpoints, thin: validate → call service → return
│   │   ├── services/          # the actual logic: stats, reminders, AI, keywords, email
│   │   └── seed.py            # demo data
│   ├── alembic/versions/      # database migrations
│   └── tests/
├── frontend/src/
│   ├── api/client.ts          # fetch wrapper: token, JSON, error messages
│   ├── api/hooks.ts           # one React Query hook per API call
│   ├── auth/                  # login state (React Context)
│   ├── components/            # KanbanBoard, ApplicationForm, Modal, …
│   └── pages/                 # Board, Application detail, Stats, AI Tools, Settings, Login
├── docker-compose.yml         # db + mailpit + backend + frontend (nginx)
└── .github/workflows/ci.yml
```

### A request, end to end

Example: dragging a card to "Interview".

1. **`KanbanBoard.tsx`** works out the drop index from the mouse position and calls `onMove(id, "interview", 0)`.
2. **`useMoveApplication`** updates the React Query cache *first* (an optimistic update, so the card moves instantly), then sends `POST /api/applications/7/move`.
3. **nginx** (Docker) or the **Vite proxy** (dev) forwards `/api/*` to FastAPI.
4. **`deps.py`** decodes the JWT to get the user, then loads application 7 and returns 404 if it isn't theirs.
5. **`services/applications.py`** records a `StatusChange`, reschedules the follow-up, and renumbers both columns.
6. The response comes back. If it failed, the cache rolls back and the card jumps back.

### Design decisions worth knowing (good interview material)

- **Routers vs services:** routers only handle HTTP. Business rules live in `services/`, so they can be tested without HTTP.
- **Status history table:** the funnel needs to know whether an app *ever* reached Interview, even if it's now Rejected. Storing only the current status would lose that.
- **404 instead of 403** for other users' data, so an attacker can't even learn that an ID exists.
- **SSRF protection:** the auto-fill fetches URLs server-side, so it refuses private and loopback addresses (otherwise someone could make your server fetch `http://localhost:5432` or cloud metadata).
- **Graceful AI fallback:** every AI feature has an offline path, and the response says which one ran (`source: "llm" | "keyword"`).
- **Background job in-process:** the reminder loop is a simple asyncio task. The trade-off: with several API replicas, each would send emails. The fix at scale is a separate worker (Celery/RQ) or a DB lock.
- **Migrations in CI:** `alembic check` fails the build if someone changes a model without writing a migration.

### Changing the database

```bash
# 1. edit app/models.py   2. generate a migration   3. apply it
alembic revision --autogenerate -m "add referral field"
alembic upgrade head
```

Always read the generated file in `alembic/versions/` before committing it.

## Ideas to extend it

- Google OAuth login
- Upload a resume PDF instead of pasting text
- Calendar view of interviews
- Chrome extension: "Save this job" on LinkedIn
- Deploy: backend on Render/Railway/Fly.io, Postgres on Neon/Supabase, frontend on Vercel (set `VITE_API_URL` and `CORS_ORIGINS`)

## API overview

All endpoints live under `/api`. Full docs are at `/docs` when the backend is running.

| Method | Path | |
|---|---|---|
| POST | `/auth/register`, `/auth/login` | sign up / get a JWT |
| GET, PATCH, DELETE | `/users/me` | profile |
| POST | `/users/me/password` | change password |
| GET, PUT | `/users/me/resume` | saved resume text |
| GET, POST | `/applications` | list (with `?status=` and `?q=`) / create |
| GET, PATCH, DELETE | `/applications/{id}` | one application (with notes, contacts, history) |
| POST | `/applications/{id}/move` | drag & drop |
| GET, POST, DELETE | `/applications/{id}/notes[/{note_id}]` | notes |
| POST, PATCH, DELETE | `/applications/{id}/contacts[/{contact_id}]` | contacts |
| GET | `/stats` | dashboard numbers |
| GET | `/reminders` | due follow-ups |
| POST | `/reminders/{id}/snooze`, `/reminders/{id}/dismiss` | handle a reminder |
| GET | `/ai/status` | is an LLM configured? |
| POST | `/ai/match`, `/ai/tailor`, `/ai/extract` | AI features |
