import pytest

from app.services import ai
from app.services.keywords import find_skills, keyword_match

JD = """Backend Developer Intern
Company: Shopify
Location: Toronto, ON
We're looking for someone with Python, Django or FastAPI, PostgreSQL, Docker and AWS.
Experience with React and CI/CD (GitHub Actions) is a plus."""

RESUME = "Built REST APIs with Python and Django on PostgreSQL. Frontend in React. Used Git daily."


def test_find_skills_avoids_false_positives():
    assert find_skills("I'd like to express interest; rest of the team is in CI") == []
    assert "C++" in find_skills("Strong C++ and Go lang skills")
    assert "Node.js" in find_skills("Experience with Node.js")


def test_keyword_match():
    m = keyword_match(JD, RESUME)
    assert set(m["matched_keywords"]) >= {"Python", "Django", "PostgreSQL", "React"}
    assert set(m["missing_keywords"]) >= {"Docker", "AWS", "FastAPI", "CI/CD"}
    assert 0 < m["score"] < 100


def test_match_endpoint_uses_saved_resume(client, auth):
    r = client.post("/api/ai/match", json={"job_description": JD}, headers=auth)
    assert r.status_code == 400  # no resume saved yet

    client.put("/api/users/me/resume", json={"resume_text": RESUME}, headers=auth)
    r = client.post("/api/ai/match", json={"job_description": JD}, headers=auth)
    assert r.status_code == 200
    body = r.json()
    assert body["source"] == "keyword"
    assert "Docker" in body["missing_keywords"]


def test_tailor_fallback(client, auth):
    r = client.post(
        "/api/ai/tailor", json={"job_description": JD, "resume_text": RESUME, "count": 3}, headers=auth
    )
    assert r.status_code == 200
    assert len(r.json()["bullets"]) == 3


def test_extract_from_text(client, auth):
    r = client.post("/api/ai/extract", json={"text": JD}, headers=auth)
    body = r.json()
    assert body["company"] == "Shopify"
    assert body["location"] == "Toronto, ON"
    assert body["role"] == "Backend Developer Intern"


def test_extract_rejects_private_urls(client, auth):
    for url in (
        "http://localhost:5432",
        "http://127.0.0.1/",
        "http://169.254.169.254/latest",
        "file:///etc/passwd",
    ):
        r = client.post("/api/ai/extract", json={"url": url}, headers=auth)
        assert r.status_code == 422, url


def test_extract_needs_input(client, auth):
    assert client.post("/api/ai/extract", json={}, headers=auth).status_code == 422


def test_html_to_text():
    title, text = ai.html_to_text(
        "<html><head><title>SWE Intern - Cohere</title><style>x{}</style></head>"
        "<body><h1>SWE Intern</h1><script>evil()</script><p>Work on LLMs</p></body></html>"
    )
    assert title == "SWE Intern - Cohere"
    assert "evil" not in text and "Work on LLMs" in text
    out = ai._heuristic_extract(title, text)
    assert out["company"] == "Cohere"


def test_llm_path_used_when_available(monkeypatch):
    monkeypatch.setattr(
        ai,
        "chat_json",
        lambda system, user: {
            "score": 140,  # out of range -> clamped
            "matched_keywords": ["Python"],
            "missing_keywords": ["Docker"],
            "summary": "Good fit.",
        },
    )
    out = ai.match_resume(JD, RESUME)
    assert out == {
        "score": 100,
        "matched_keywords": ["Python"],
        "missing_keywords": ["Docker"],
        "summary": "Good fit.",
        "source": "llm",
    }


def test_llm_failure_falls_back(monkeypatch):
    def boom(*_):
        raise ai.LLMError("down")

    monkeypatch.setattr(ai, "chat_json", boom)
    assert ai.match_resume(JD, RESUME)["source"] == "keyword"
    assert ai.tailor_bullets(JD, RESUME, 2)["source"] == "keyword"
    assert ai.extract_job(None, JD)["source"] == "keyword"


def test_chat_json_parses_fenced_json(monkeypatch):
    class FakeResp:
        def raise_for_status(self):
            pass

        def json(self):
            return {"choices": [{"message": {"content": '```json\n{"bullets": ["a"]}\n```'}}]}

    monkeypatch.setattr(
        ai,
        "get_settings",
        lambda: type(
            "S",
            (),
            {
                "ai_enabled": True,
                "llm_base_url": "https://x",
                "llm_api_key": "k",
                "llm_model": "m",
                "llm_timeout_seconds": 1,
            },
        )(),
    )
    monkeypatch.setattr(ai.httpx, "post", lambda *a, **k: FakeResp())
    assert ai.chat_json("s", "u") == {"bullets": ["a"]}


def test_chat_json_disabled():
    with pytest.raises(ai.LLMError):
        ai.chat_json("s", "u")
