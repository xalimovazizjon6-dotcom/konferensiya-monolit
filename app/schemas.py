import re
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ---------- Auth Schemas ----------
class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=3, max_length=150)
    email: str = Field(..., min_length=5, max_length=180)
    username: str = Field(..., min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9._-]+$")
    password: str = Field(..., min_length=6, max_length=128)
    affiliation: str = Field(default="Mustaqil tadqiqotchi", min_length=2, max_length=220)
    academic_title: str = Field(default="Tadqiqotchi", min_length=2, max_length=120)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        v = v.strip().lower()
        if not EMAIL_REGEX.match(v):
            raise ValueError("Noto‘g‘ri elektron pochta manzili kiritildi")
        return v

    @field_validator("username")
    @classmethod
    def clean_username(cls, v: str) -> str:
        return v.strip().lower()

    @field_validator("full_name", "affiliation", "academic_title")
    @classmethod
    def strip_fields(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Maydon bo‘sh bo‘lishi mumkin emas")
        return v


class LoginRequest(BaseModel):
    login: str = Field(..., min_length=3, max_length=180, description="Login yoki email")
    password: str = Field(..., min_length=4, max_length=128)


class UserOut(BaseModel):
    id: int
    full_name: str
    email: str
    username: str
    role: str
    affiliation: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class RegisterResponse(BaseModel):
    message: str
    email_sent: bool
    email_status: str
    username: str
    email: str
    generated_password: Optional[str] = None
    user: UserOut


# ---------- Author Schemas ----------
class AuthorBase(BaseModel):
    full_name: str = Field(..., min_length=3, max_length=150)
    email: str = Field(..., min_length=5, max_length=180)
    affiliation: str = Field(..., min_length=2, max_length=220)
    academic_title: str = Field(default="Tadqiqotchi", min_length=2, max_length=120)
    orcid: Optional[str] = Field(default=None, max_length=40)
    country: str = Field(default="O‘zbekiston", min_length=2, max_length=80)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        v = v.strip().lower()
        if not EMAIL_REGEX.match(v):
            raise ValueError("Noto‘g‘ri elektron pochta manzili kiritildi")
        return v

    @field_validator("full_name", "affiliation", "academic_title", "country")
    @classmethod
    def strip_strings(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Maydon bo‘sh bo‘lishi mumkin emas")
        return v


class AuthorCreate(AuthorBase):
    pass


class AuthorUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=3, max_length=150)
    email: Optional[str] = Field(default=None, min_length=5, max_length=180)
    affiliation: Optional[str] = Field(default=None, min_length=2, max_length=220)
    academic_title: Optional[str] = Field(default=None, min_length=2, max_length=120)
    orcid: Optional[str] = Field(default=None, max_length=40)
    country: Optional[str] = Field(default=None, min_length=2, max_length=80)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        v = v.strip().lower()
        if not EMAIL_REGEX.match(v):
            raise ValueError("Noto‘g‘ri elektron pochta manzili kiritildi")
        return v


class AuthorOut(AuthorBase):
    id: int
    created_at: datetime
    paper_count: int = 0

    model_config = ConfigDict(from_attributes=True)


# ---------- Status Schemas ----------
class StatusBase(BaseModel):
    code: str = Field(..., min_length=2, max_length=40, pattern=r"^[a-z0-9_]+$")
    name: str = Field(..., min_length=2, max_length=80)
    color: str = Field(default="#38bdf8", pattern=r"^#[0-9a-fA-F]{6}$")
    description: Optional[str] = Field(default=None, max_length=250)
    sort_order: int = Field(default=0, ge=0, le=100)


class StatusCreate(StatusBase):
    pass


class StatusUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=80)
    color: Optional[str] = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")
    description: Optional[str] = Field(default=None, max_length=250)
    sort_order: Optional[int] = Field(default=None, ge=0, le=100)


class StatusOut(StatusBase):
    id: int
    paper_count: int = 0

    model_config = ConfigDict(from_attributes=True)


# ---------- Review Schemas ----------
class ReviewBase(BaseModel):
    paper_id: int = Field(..., ge=1)
    reviewer_name: str = Field(..., min_length=3, max_length=150)
    reviewer_affiliation: str = Field(default="Ekspert kengashi", min_length=2, max_length=200)
    score: int = Field(..., ge=1, le=10)
    originality: int = Field(default=8, ge=1, le=10)
    clarity: int = Field(default=8, ge=1, le=10)
    recommendation: str = Field(
        default="accept",
        pattern=r"^(accept|minor_revision|major_revision|reject)$",
    )
    comment: str = Field(..., min_length=10, max_length=2000)


class ReviewCreate(ReviewBase):
    pass


class ReviewUpdate(BaseModel):
    reviewer_name: Optional[str] = Field(default=None, min_length=3, max_length=150)
    reviewer_affiliation: Optional[str] = Field(default=None, min_length=2, max_length=200)
    score: Optional[int] = Field(default=None, ge=1, le=10)
    originality: Optional[int] = Field(default=None, ge=1, le=10)
    clarity: Optional[int] = Field(default=None, ge=1, le=10)
    recommendation: Optional[str] = Field(
        default=None,
        pattern=r"^(accept|minor_revision|major_revision|reject)$",
    )
    comment: Optional[str] = Field(default=None, min_length=10, max_length=2000)


class ReviewOut(ReviewBase):
    id: int
    paper_title: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------- Notification Schemas ----------
class NotificationOut(BaseModel):
    id: int
    paper_id: int
    paper_title: Optional[str] = None
    recipient_name: str
    recipient_email: str
    event_type: str
    subject: str
    message: str
    channel: str
    delivery_status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class NotificationTrigger(BaseModel):
    channel: str = Field(default="email", pattern=r"^(email|portal|sms)$")
    custom_note: Optional[str] = Field(default=None, max_length=500)


# ---------- Paper Schemas ----------
class PaperBase(BaseModel):
    title: str = Field(..., min_length=5, max_length=260)
    abstract: str = Field(..., min_length=20, max_length=4000)
    keywords: str = Field(..., min_length=3, max_length=300)
    track: str = Field(..., min_length=2, max_length=120)
    page_count: int = Field(default=6, ge=2, le=50)
    doi: Optional[str] = Field(default=None, max_length=100)
    paper_url: Optional[str] = Field(default=None, max_length=500)
    author_id: int = Field(..., ge=1)
    status_id: Optional[int] = Field(default=None, ge=1)

    @field_validator("title", "abstract", "keywords", "track")
    @classmethod
    def strip_text(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Maydon bo‘sh bo‘lishi mumkin emas")
        return v


class PaperCreate(PaperBase):
    pass


class PaperUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=5, max_length=260)
    abstract: Optional[str] = Field(default=None, min_length=20, max_length=4000)
    keywords: Optional[str] = Field(default=None, min_length=3, max_length=300)
    track: Optional[str] = Field(default=None, min_length=2, max_length=120)
    page_count: Optional[int] = Field(default=None, ge=2, le=50)
    doi: Optional[str] = Field(default=None, max_length=100)
    paper_url: Optional[str] = Field(default=None, max_length=500)
    author_id: Optional[int] = Field(default=None, ge=1)
    status_id: Optional[int] = Field(default=None, ge=1)


class PaperStatusChange(BaseModel):
    status_id: int = Field(..., ge=1)
    notify: bool = Field(default=True)
    channel: str = Field(default="email", pattern=r"^(email|portal|sms)$")


class PaperOut(BaseModel):
    id: int
    title: str
    abstract: str
    keywords: str
    track: str
    page_count: int
    doi: Optional[str] = None
    paper_url: Optional[str] = None
    file_name: Optional[str] = None
    has_file: bool = False
    author_id: int
    author_name: str
    author_email: str
    author_affiliation: str
    status_id: int
    status_code: str
    status_name: str
    status_color: str
    avg_score: Optional[float] = None
    review_count: int = 0
    notification_count: int = 0
    submitted_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PaperDetailOut(PaperOut):
    reviews: list[ReviewOut] = []
    notifications: list[NotificationOut] = []
