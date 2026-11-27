"""AI features: resume match score, tailored bullets, job-posting extraction.

Each feature tries the LLM first (if an API key is set) and falls back to the
offline keyword logic if there's no key or the call fails. The result always
says which path produced it (`source`: "llm" or "keyword").

Works with any OpenAI-compatible API (OpenAI, DeepSeek, Groq, Ollama, ...):
just change LLM_BASE_URL and LLM_MODEL.
"""

import ipaddress
import json
import logging
import re
import socket
from html.parser import HTMLParser
from urllib.parse import urlparse

import httpx

from app.config import get_settings
from app.services.keywords import find_skills, keyword_match

log = logging.getLogger("jobtrack.ai")


class LLMError(Exception):
    pass


class FetchError(Exception):
    pass


# ---------------------------------------------------------------- LLM client
def chat_json(system: str, user: str) -> dict:
    """Call the chat completions API and parse a JSON object from the reply."""
    s = get_settings()
    if not s.ai_enabled:
        raise LLMError("LLM disabled")
    try:
        resp = httpx.post(
            f"{s.llm_base_url.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {s.llm_api_key}"},
            json={
                "model": s.llm_model,
                "temperature": 0.2,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            },
            timeout=s.llm_timeout_seconds,
        )
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
    except (httpx.HTTPError, KeyError, IndexError, ValueError) as e:
        raise LLMError(f"LLM request failed: {e}") from e

    # Some models wrap JSON in ```json fences; strip them.
    content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content.strip())
    try:
        data = json.loads(content)
    except json.JSONDecodeError as e:
        raise LLMError("LLM did not return valid JSON") from e
    if not isinstance(data, dict):
        raise LLMError("LLM JSON was not an object")
    return data


def _str_list(value, limit: int = 30) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(v).strip() for v in value if str(v).strip()][:limit]


# ---------------------------------------------------------------- Match score
MATCH_PROMPT = """You are a strict technical recruiter. Compare the resume to the job description.
Return ONLY a JSON object with keys:
  "score": integer 0-100 (how well the resume fits the job's requirements),
  "matched_keywords": list of important skills/requirements the resume shows,
  "missing_keywords": list of important skills/requirements the resume lacks,
  "summary": 2-3 sentences of honest, specific feedback.
Keep keywords short (1-3 words)."""


def match_resume(job_description: str, resume: str) -> dict:
    try:
        data = chat_json(MATCH_PROMPT, f"JOB DESCRIPTION:\n{job_description}\n\nRESUME:\n{resume}")
        score = int(data.get("score", 0))
        return {
            "score": max(0, min(100, score)),
            "matched_keywords": _str_list(data.get("matched_keywords")),
            "missing_keywords": _str_list(data.get("missing_keywords")),
            "summary": str(data.get("summary", "")).strip() or "No summary returned.",
            "source": "llm",
        }
    except (LLMError, ValueError, TypeError) as e:
        log.info("Falling back to keyword match: %s", e)
        return {**keyword_match(job_description, resume), "source": "keyword"}


# ---------------------------------------------------------------- Tailored bullets
TAILOR_PROMPT = """You are an expert resume coach for software engineering roles.
Rewrite or create resume bullet points so the candidate fits the job better.
Rules: only use experience that is actually in the resume (never invent jobs,
numbers or technologies the candidate doesn't have); start with a strong verb;
mention relevant technologies from the job description when the resume supports it;
one line each, under 30 words.
Return ONLY a JSON object: {"bullets": ["...", "..."]}"""


def tailor_bullets(job_description: str, resume: str, count: int) -> dict:
    try:
        data = chat_json(
            TAILOR_PROMPT,
            f"Write {count} bullets.\n\nJOB DESCRIPTION:\n{job_description}\n\nRESUME:\n{resume}",
        )
        bullets = _str_list(data.get("bullets"), limit=count)
        if bullets:
            return {"bullets": bullets, "source": "llm"}
        raise LLMError("No bullets returned")
    except LLMError as e:
        log.info("Falling back to keyword tailoring: %s", e)
        return {"bullets": _fallback_bullets(job_description, resume, count), "source": "keyword"}


def _fallback_bullets(job_description: str, resume: str, count: int) -> list[str]:
    """Without an LLM we can't rewrite prose, so give concrete, honest suggestions."""
    m = keyword_match(job_description, resume)
    tips: list[str] = []
    for kw in m["matched_keywords"]:
        tips.append(
            f"Move a bullet that uses {kw} near the top, and name {kw} explicitly "
            f'(e.g. "Built X with {kw}, resulting in Y").'
        )
    for kw in m["missing_keywords"]:
        tips.append(
            f"The job asks for {kw}. If you've used it (course, side project, internship), add a bullet; "
            f"if not, consider a small project with it."
        )
    if not tips:
        tips.append("Quantify impact in each bullet: what you built, the tech used, and a measurable result.")
    return tips[:count]


# ---------------------------------------------------------------- Extraction
EXTRACT_PROMPT = """Extract job posting details from the text.
Return ONLY a JSON object with keys "company", "role", "location", "job_description".
"job_description" should be the cleaned-up posting text (responsibilities + requirements),
max ~4000 characters. Use "" for anything you can't find."""


class _TextExtractor(HTMLParser):
    """Minimal HTML -> text, skipping scripts/styles. Also grabs <title>."""

    SKIP = {"script", "style", "noscript", "svg", "head"}
    BLOCK = {"p", "div", "li", "br", "h1", "h2", "h3", "h4", "tr", "section", "ul", "ol"}

    def __init__(self):
        super().__init__()
        self.parts: list[str] = []
        self.title = ""
        self._skip = 0
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self._in_title = True
        if tag in self.SKIP:
            self._skip += 1
        if tag in self.BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag in self.SKIP and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif not self._skip:
            self.parts.append(data)

    def text(self) -> str:
        raw = "".join(self.parts)
        lines = [re.sub(r"[ \t\xa0]+", " ", ln).strip() for ln in raw.splitlines()]
        return "\n".join(ln for ln in lines if ln)


def html_to_text(html: str) -> tuple[str, str]:
    p = _TextExtractor()
    p.feed(html)
    return p.title.strip(), p.text()


def _check_public_url(url: str) -> None:
    """Block SSRF: only fetch http(s) URLs that resolve to public IPs.

    Without this, someone could ask the server to fetch http://localhost:5432
    or a cloud metadata endpoint like http://169.254.169.254.
    """
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise FetchError("Only http(s) URLs are allowed")
    try:
        infos = socket.getaddrinfo(parsed.hostname, parsed.port or 443)
    except socket.gaierror as e:
        raise FetchError("Could not resolve host") from e
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if not ip.is_global:
            raise FetchError("That address is not allowed")


def fetch_page(url: str) -> tuple[str, str]:
    """Fetch a URL and return (title, visible_text). Follows up to 5 redirects safely."""
    current = url
    for _ in range(6):
        _check_public_url(current)
        try:
            resp = httpx.get(
                current,
                timeout=10,
                follow_redirects=False,
                headers={"User-Agent": "Mozilla/5.0 (JobTrack job-posting importer)"},
            )
        except httpx.HTTPError as e:
            raise FetchError(f"Could not fetch the page: {e}") from e
        if resp.is_redirect and "location" in resp.headers:
            current = str(resp.url.join(resp.headers["location"]))
            continue
        if resp.status_code >= 400:
            raise FetchError(f"The page returned HTTP {resp.status_code}")
        title, text = html_to_text(resp.text[:2_000_000])
        return title, text[:20_000]
    raise FetchError("Too many redirects")


_TITLE_SPLIT = re.compile(r"\s+(?:-|–|—|\||at|@)\s+", re.IGNORECASE)
_FIELD = {
    "company": re.compile(r"^(?:company|employer|organization)\s*[:\-]\s*(.+)$", re.I | re.M),
    "role": re.compile(r"^(?:job title|title|role|position)\s*[:\-]\s*(.+)$", re.I | re.M),
    "location": re.compile(r"^(?:location|based in|office)\s*[:\-]\s*(.+)$", re.I | re.M),
}
_LOCATION_GUESS = re.compile(
    r"\b(remote|hybrid|(?:[A-Z][a-z]+(?: [A-Z][a-z]+)?),\s*(?:ON|BC|QC|AB|MB|NS|NB|SK|NL|PE|"
    r"Ontario|British Columbia|Quebec|Alberta|[A-Z]{2}))\b"
)


def _heuristic_extract(title: str, text: str) -> dict:
    out = {"company": "", "role": "", "location": "", "job_description": text[:4000]}
    for key, pat in _FIELD.items():
        m = pat.search(text)
        if m:
            out[key] = m.group(1).strip()[:255]

    if title and not (out["role"] and out["company"]):
        bits = [b.strip() for b in _TITLE_SPLIT.split(title) if b.strip()]
        if bits and not out["role"]:
            out["role"] = bits[0][:255]
        if len(bits) > 1 and not out["company"]:
            out["company"] = bits[1][:255]

    if not out["role"]:
        first = next((ln for ln in text.splitlines() if 3 < len(ln) < 120), "")
        out["role"] = first[:255]
    if not out["location"]:
        m = _LOCATION_GUESS.search(text)
        if m:
            out["location"] = m.group(1)
    return out


def extract_job(url: str | None, text: str | None) -> dict:
    title = ""
    if url:
        title, page_text = fetch_page(url)
        text = page_text if not text else f"{text}\n\n{page_text}"
    text = (text or "").strip()

    try:
        data = chat_json(EXTRACT_PROMPT, f"PAGE TITLE: {title}\n\nTEXT:\n{text[:15000]}")
        keys = ("company", "role", "location", "job_description")
        result = {k: str(data.get(k, "") or "").strip() for k in keys}
        if not result["job_description"]:
            result["job_description"] = text[:4000]
        return {**result, "source": "llm"}
    except LLMError as e:
        log.info("Falling back to heuristic extraction: %s", e)
        return {**_heuristic_extract(title, text), "source": "keyword"}


__all__ = ["match_resume", "tailor_bullets", "extract_job", "FetchError", "find_skills"]
