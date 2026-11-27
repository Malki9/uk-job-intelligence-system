
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)

from sqlalchemy.orm import Mapped, mapped_column

from .connection import Base


def utc_now():
    return datetime.now(timezone.utc)


# ==========================================
# 1. EMPLOYERS
# ==========================================

class Employer(Base):
    __tablename__ = "employers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    name: Mapped[str] = mapped_column(String(255), nullable=False)

    normalized_name: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )

    website: Mapped[str | None] = mapped_column(String(500))

    country: Mapped[str | None] = mapped_column(String(100))

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )


# ==========================================
# 2. JOB SOURCES
# ==========================================

class JobSource(Base):
    __tablename__ = "job_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    source_name: Mapped[str] = mapped_column(
        String(150), unique=True, nullable=False
    )

    source_type: Mapped[str | None] = mapped_column(String(100))

    source_url: Mapped[str | None] = mapped_column(String(500))

    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True
    )


# ==========================================
# 3. JOB CATEGORIES
# ==========================================

class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    category_name: Mapped[str] = mapped_column(
        String(150), unique=True, nullable=False
    )

    description: Mapped[str | None] = mapped_column(Text)


# ==========================================
# 4. JOB VACANCIES
# ==========================================

class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    employer_id: Mapped[int | None] = mapped_column(
        ForeignKey("employers.id")
    )

    source_id: Mapped[int | None] = mapped_column(
        ForeignKey("job_sources.id")
    )

    title: Mapped[str] = mapped_column(
        String(255), nullable=False
    )

    description: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    location: Mapped[str | None] = mapped_column(String(255))

    country: Mapped[str | None] = mapped_column(String(100))

    work_type: Mapped[str | None] = mapped_column(String(50))

    employment_type: Mapped[str | None] = mapped_column(
        String(100)
    )

    salary_min: Mapped[float | None] = mapped_column(
        Numeric(12, 2)
    )

    salary_max: Mapped[float | None] = mapped_column(
        Numeric(12, 2)
    )

    salary_currency: Mapped[str | None] = mapped_column(
        String(3)
    )

    salary_period: Mapped[str | None] = mapped_column(
        String(50)
    )

    job_url: Mapped[str] = mapped_column(
        String(1000), unique=True, nullable=False
    )

    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )

    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )

    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )

    content_hash: Mapped[str | None] = mapped_column(String(64))

    processing_status: Mapped[str] = mapped_column(
        String(50), default="pending"
    )


# ==========================================
# 5. JOB ANALYSIS
# ==========================================

class JobAnalysis(Base):
    __tablename__ = "job_analysis"

    __table_args__ = (
        UniqueConstraint(
            "job_id",
            "content_hash",
            name="uq_job_analysis_version"
        ),
        Index("idx_analysis_job_id", "job_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id"), nullable=False
    )

    category_id: Mapped[int | None] = mapped_column(
        ForeignKey("categories.id")
    )

    job_level: Mapped[str | None] = mapped_column(String(100))

    experience_level: Mapped[str] = mapped_column(
        String(50), default="unknown"
    )

    experience_years: Mapped[str | None] = mapped_column(
        String(100)
    )

    graduate_suitable: Mapped[bool | None] = mapped_column(
        Boolean
    )

    is_relevant: Mapped[bool | None] = mapped_column(
        Boolean
    )

    analysis_summary: Mapped[str | None] = mapped_column(Text)

    model_name: Mapped[str | None] = mapped_column(String(100))

    prompt_version: Mapped[str | None] = mapped_column(
        String(50)
    )

    content_hash: Mapped[str] = mapped_column(
        String(64), nullable=False
    )

    analysed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )


# ==========================================
# 6. TECHNICAL SKILLS
# ==========================================

class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    skill_name: Mapped[str] = mapped_column(
        String(150), unique=True, nullable=False
    )

    skill_category: Mapped[str | None] = mapped_column(
        String(100)
    )


# ==========================================
# 7. JOB ANALYSIS - SKILLS
# ==========================================

class JobAnalysisSkill(Base):
    __tablename__ = "job_analysis_skills"

    __table_args__ = (
        UniqueConstraint(
            "analysis_id",
            "skill_id",
            "skill_type",
            name="uq_analysis_skill_type"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    analysis_id: Mapped[int] = mapped_column(
        ForeignKey("job_analysis.id"), nullable=False
    )

    skill_id: Mapped[int] = mapped_column(
        ForeignKey("skills.id"), nullable=False
    )

    skill_type: Mapped[str] = mapped_column(
        String(50), default="required"
    )


# ==========================================
# 8. VACANCY SIGHTINGS
# ==========================================

class VacancySighting(Base):
    __tablename__ = "vacancy_sightings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id"), nullable=False
    )

    seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )

    content_hash: Mapped[str | None] = mapped_column(String(64))

    source_status: Mapped[str | None] = mapped_column(
        String(50)
    )

# ==========================================
# 9. VACANCY HISTORICAL SNAPSHOTS
# ==========================================

class VacancySnapshot(Base):

    __tablename__ = "vacancy_snapshots"

    __table_args__ = (
        Index(
            "idx_snapshot_job_date",
            "job_id",
            "observed_at"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id"),
        nullable=False
    )

    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    salary_min: Mapped[float | None] = mapped_column(
        Numeric(12, 2),
        nullable=True
    )

    salary_max: Mapped[float | None] = mapped_column(
        Numeric(12, 2),
        nullable=True
    )

    salary_currency: Mapped[str | None] = mapped_column(
        String(3),
        nullable=True
    )

    salary_period: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    content_hash: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True
    )


# ==========================================
# 9. SPONSORSHIP EVIDENCE
# ==========================================

class SponsorshipEvidence(Base):
    __tablename__ = "sponsorship_evidence"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id"), nullable=False
    )

    evidence_type: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    evidence_text: Mapped[str | None] = mapped_column(Text)

    evidence_url: Mapped[str | None] = mapped_column(
        String(1000)
    )

    confidence_score: Mapped[float | None] = mapped_column(
        Float
    )

    checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )


# ==========================================
# 10. EMPLOYER REGISTER MATCHES
# ==========================================

class EmployerRegisterMatch(Base):
    __tablename__ = "employer_register_matches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    employer_id: Mapped[int] = mapped_column(
        ForeignKey("employers.id"), nullable=False
    )

    register_name: Mapped[str] = mapped_column(
        String(255), nullable=False
    )

    match_status: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    matched_employer_name: Mapped[str | None] = mapped_column(
        String(255)
    )

    source_url: Mapped[str | None] = mapped_column(
        String(1000)
    )

    checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )
