"""Pydantic schemas = the shape of JSON going in and out of the API.

Models (models.py) describe the database. Schemas describe the API contract.
Keeping them separate means you never accidentally leak e.g. hashed_password.
"""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

from app.models import Status


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- Auth / users ----------
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(default="", max_length=255)


class UserOut(ORM):
    id: int
    email: EmailStr
    full_name: str
    email_reminders: bool
    has_resume: bool = False
    created_at: datetime


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, max_length=255)
    email_reminders: bool | None = None


class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ResumeIn(BaseModel):
    resume_text: str = Field(max_length=50_000)


class ResumeOut(BaseModel):
    resume_text: str


# ---------- Notes & contacts ----------
class NoteCreate(BaseModel):
    content: str = Field(min_length=1, max_length=10_000)


class NoteOut(ORM):
    id: int
    content: str
    created_at: datetime


class ContactBase(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    title: str = Field(default="", max_length=255)
    email: str = Field(default="", max_length=255)
    linkedin: str = Field(default="", max_length=2048)


class ContactCreate(ContactBase):
    pass


class ContactUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    title: str | None = Field(default=None, max_length=255)
    email: str | None = Field(default=None, max_length=255)
    linkedin: str | None = Field(default=None, max_length=2048)


class ContactOut(ORM, ContactBase):
    id: int


class StatusChangeOut(ORM):
    from_status: Status | None
    to_status: Status
    changed_at: datetime


# ---------- Applications ----------
class _SalaryCheck(BaseModel):
    @model_validator(mode="after")
    def check_salary(self):
        lo, hi = getattr(self, "salary_min", None), getattr(self, "salary_max", None)
        if lo is not None and hi is not None and lo > hi:
            raise ValueError("salary_min cannot be greater than salary_max")
        return self


class ApplicationCreate(_SalaryCheck):
    company: str = Field(min_length=1, max_length=255)
    role: str = Field(min_length=1, max_length=255)
    location: str = Field(default="", max_length=255)
    url: str = Field(default="", max_length=2048)
    salary_min: int | None = Field(default=None, ge=0)
    salary_max: int | None = Field(default=None, ge=0)
    job_description: str = Field(default="", max_length=50_000)
    status: Status = Status.APPLIED
    applied_date: date | None = None
    follow_up_date: date | None = None


class ApplicationUpdate(_SalaryCheck):
    """All optional: send only what changed (PATCH semantics)."""

    company: str | None = Field(default=None, min_length=1, max_length=255)
    role: str | None = Field(default=None, min_length=1, max_length=255)
    location: str | None = Field(default=None, max_length=255)
    url: str | None = Field(default=None, max_length=2048)
    salary_min: int | None = Field(default=None, ge=0)
    salary_max: int | None = Field(default=None, ge=0)
    job_description: str | None = Field(default=None, max_length=50_000)
    status: Status | None = None
    applied_date: date | None = None
    follow_up_date: date | None = None


class ApplicationMove(BaseModel):
    """Body for drag-and-drop on the board."""

    status: Status
    position: int = Field(ge=0)


class ApplicationSummary(ORM):
    """Lightweight version used on the board."""

    id: int
    company: str
    role: str
    location: str
    status: Status
    position: int
    applied_date: date | None
    follow_up_date: date | None
    salary_min: int | None
    salary_max: int | None
    updated_at: datetime


class ApplicationOut(ApplicationSummary):
    url: str
    job_description: str
    reminder_sent: bool
    created_at: datetime
    notes: list[NoteOut] = []
    contacts: list[ContactOut] = []
    status_changes: list[StatusChangeOut] = []


# ---------- Stats ----------
class WeekCount(BaseModel):
    week_start: date
    count: int


class FunnelStage(BaseModel):
    status: Status
    count: int


class StatsOut(BaseModel):
    total: int
    active: int
    by_status: dict[str, int]
    per_week: list[WeekCount]
    funnel: list[FunnelStage]
    response_rate: float  # share of submitted applications that got any reply
    interview_rate: float  # share that reached interview or further
    offer_rate: float
    stuck_stage: Status | None  # stage with the biggest drop-off


# ---------- Reminders ----------
class ReminderOut(ORM):
    id: int
    company: str
    role: str
    status: Status
    follow_up_date: date
    days_overdue: int


# ---------- AI ----------
class MatchRequest(BaseModel):
    job_description: str = Field(min_length=20, max_length=50_000)
    resume_text: str | None = Field(
        default=None, max_length=50_000, description="Defaults to your saved resume"
    )


class MatchResult(BaseModel):
    score: int = Field(ge=0, le=100)
    matched_keywords: list[str]
    missing_keywords: list[str]
    summary: str
    source: str  # "llm" or "keyword"


class TailorRequest(MatchRequest):
    count: int = Field(default=5, ge=1, le=10)


class TailorResult(BaseModel):
    bullets: list[str]
    source: str


class ExtractRequest(BaseModel):
    url: str | None = Field(default=None, max_length=2048)
    text: str | None = Field(default=None, max_length=50_000)

    @model_validator(mode="after")
    def need_one(self):
        if not (self.url or self.text):
            raise ValueError("Provide either url or text")
        return self


class ExtractResult(BaseModel):
    company: str
    role: str
    location: str
    job_description: str
    source: str


class AIStatus(BaseModel):
    llm_enabled: bool
    model: str | None
