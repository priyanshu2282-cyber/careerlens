from sqlalchemy import event
from sqlalchemy.dialects.postgresql import ARRAY
from app.services.job_matching import normalize_skill
from sqlalchemy import (
    Column, Integer, String, Text,
    ForeignKey, DateTime, JSON,
    UniqueConstraint, func, Date, BigInteger, Index
)
from sqlalchemy import Boolean, true
from pgvector.sqlalchemy import Vector
from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    email = Column(
        String(255), unique=True,
        index=True, nullable=False
    )
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), default="candidate", nullable=False)

    token_version = Column(Integer, nullable=False, server_default="0")
    active = Column(Boolean, nullable=False, server_default=true())
    preferences = Column(JSON, default=dict, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )


class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True)
    title = Column(String(200), nullable=False)
    company = Column(String(200), nullable=False)
    location = Column(String(200), nullable=False)

    description = Column(Text, nullable=False)
    skills = Column(JSON, default=list, nullable=False)
    experience_level = Column(String(100))
    normalized_skills = Column(ARRAY(Text), nullable=False, server_default="{}")
    embedding = Column(Vector(768),       nullable=True)
    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default=true()
    )
    employment_type = Column(String(100))
    apply_url = Column(Text)
    source = Column(String(100), default="curated")
    external_id = Column(String(255))

    posted_at = Column(DateTime(timezone=True))
    last_verified_at = Column(DateTime(timezone=True))

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    __table_args__ = (
        UniqueConstraint("source", "external_id"),
        Index("ix_jobs_skill_lookup", "normalized_skills", postgresql_using="gin"),
        Index("ix_jobs_active_verified", "is_active", "last_verified_at"),
    )


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False
    )

    filename = Column(String(255), nullable=False)
    extracted_text = Column(Text, nullable=False)
    pages = Column(JSON, default=list)
    profile = Column(JSON, default=dict)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )


class SavedJob(Base):
    __tablename__ = "saved_jobs"

    id = Column(Integer, primary_key=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )

    job_id = Column(
        Integer,
        ForeignKey("jobs.id", ondelete="CASCADE"),
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint("user_id", "job_id"),
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False
    )

    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

class AIUsage(Base):
    __tablename__ = "ai_usage"

    day = Column(Date, primary_key=True)
    actor = Column(String(48), primary_key=True)
    units = Column(BigInteger, nullable=False)


@event.listens_for(Job, "before_insert")
@event.listens_for(Job, "before_update")
def sync_normalized_skills(mapper, connection, job):
    job.normalized_skills = sorted({normalize_skill(s) for s in job.skills or []})
