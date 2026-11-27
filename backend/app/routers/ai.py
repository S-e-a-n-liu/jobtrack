"""AI endpoints. The heavy lifting lives in app/services/ai.py.

These are plain `def` (not `async def`) on purpose: the LLM call is a blocking
HTTP request, and FastAPI runs sync endpoints in a thread pool so they don't
freeze the server.
"""

from fastapi import APIRouter, HTTPException

from app.config import get_settings
from app.deps import CurrentUser
from app.schemas import (
    AIStatus,
    ExtractRequest,
    ExtractResult,
    MatchRequest,
    MatchResult,
    TailorRequest,
    TailorResult,
)
from app.services import ai

router = APIRouter(prefix="/ai", tags=["ai"])


def _resume_for(user, override: str | None) -> str:
    resume = (override or user.resume_text or "").strip()
    if not resume:
        raise HTTPException(
            status_code=400, detail="No resume found. Paste one here or save it on the Resume page."
        )
    return resume


@router.get("/status", response_model=AIStatus)
def ai_status(_: CurrentUser) -> AIStatus:
    s = get_settings()
    return AIStatus(llm_enabled=s.ai_enabled, model=s.llm_model if s.ai_enabled else None)


@router.post("/match", response_model=MatchResult)
def match(body: MatchRequest, user: CurrentUser) -> dict:
    return ai.match_resume(body.job_description, _resume_for(user, body.resume_text))


@router.post("/tailor", response_model=TailorResult)
def tailor(body: TailorRequest, user: CurrentUser) -> dict:
    return ai.tailor_bullets(body.job_description, _resume_for(user, body.resume_text), body.count)


@router.post("/extract", response_model=ExtractResult)
def extract(body: ExtractRequest, _: CurrentUser) -> dict:
    try:
        return ai.extract_job(body.url, body.text)
    except ai.FetchError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
