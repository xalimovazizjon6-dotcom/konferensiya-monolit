from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, ForeignKey, Integer, LargeBinary, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(150), nullable=False)
    email = Column(String(180), nullable=False, unique=True, index=True)
    username = Column(String(80), nullable=False, unique=True, index=True)
    password_hash = Column(String(256), nullable=False)
    role = Column(String(20), nullable=False, default="author")  # 'author' | 'admin'
    affiliation = Column(String(220), nullable=False, default="Mustaqil tadqiqotchi")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class Author(Base):
    __tablename__ = "authors"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(150), nullable=False, index=True)
    email = Column(String(180), nullable=False, unique=True, index=True)
    affiliation = Column(String(220), nullable=False)
    academic_title = Column(String(120), nullable=False, default="Tadqiqotchi")
    orcid = Column(String(40), nullable=True)
    country = Column(String(80), nullable=False, default="O‘zbekiston")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    papers = relationship(
        "Paper", back_populates="author", cascade="all, delete-orphan"
    )


class Status(Base):
    __tablename__ = "statuses"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(40), nullable=False, unique=True, index=True)
    name = Column(String(80), nullable=False)
    color = Column(String(20), nullable=False, default="#38bdf8")
    description = Column(String(250), nullable=True)
    sort_order = Column(Integer, nullable=False, default=0)

    papers = relationship("Paper", back_populates="status")


class Paper(Base):
    __tablename__ = "papers"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(260), nullable=False, index=True)
    abstract = Column(Text, nullable=False)
    keywords = Column(String(300), nullable=False)
    track = Column(String(120), nullable=False, index=True)
    page_count = Column(Integer, nullable=False, default=6)
    doi = Column(String(100), nullable=True)
    paper_url = Column(String(500), nullable=True)
    file_name = Column(String(260), nullable=True)
    file_mime = Column(String(120), nullable=True)
    file_data = Column(LargeBinary, nullable=True)
    author_id = Column(
        Integer, ForeignKey("authors.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status_id = Column(
        Integer, ForeignKey("statuses.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    submitted_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    author = relationship("Author", back_populates="papers")
    status = relationship("Status", back_populates="papers")
    reviews = relationship(
        "Review", back_populates="paper", cascade="all, delete-orphan"
    )
    notifications = relationship(
        "Notification", back_populates="paper", cascade="all, delete-orphan"
    )


class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)
    paper_id = Column(
        Integer, ForeignKey("papers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reviewer_name = Column(String(150), nullable=False)
    reviewer_affiliation = Column(String(200), nullable=False, default="Ekspert kengashi")
    score = Column(Integer, nullable=False)
    originality = Column(Integer, nullable=False, default=8)
    clarity = Column(Integer, nullable=False, default=8)
    recommendation = Column(String(40), nullable=False, default="accept")
    comment = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    paper = relationship("Paper", back_populates="reviews")


class Notification(Base):
    """
    Maqola qabul qilinganligi haqida xabarnoma jadvali.
    1-bosqichda monolit tarkibida ishlaydi; 3-bosqichda alohida mikroservisga ajratiladi.
    """
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    paper_id = Column(
        Integer, ForeignKey("papers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    recipient_name = Column(String(150), nullable=False)
    recipient_email = Column(String(180), nullable=False)
    event_type = Column(String(50), nullable=False, default="paper_accepted")
    subject = Column(String(250), nullable=False)
    message = Column(Text, nullable=False)
    channel = Column(String(30), nullable=False, default="email")
    delivery_status = Column(String(30), nullable=False, default="sent")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    paper = relationship("Paper", back_populates="notifications")
