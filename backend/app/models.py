
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    String,
    DateTime,
    ForeignKey,
    CheckConstraint,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)

    email: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False
    )

    password_hash: Mapped[str] = mapped_column(
        String(255), nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    projects: Mapped[list[Project]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan"
    )


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    name: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    website_url: Mapped[str] = mapped_column(
        String(2048), nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    user: Mapped[User] = relationship(
        back_populates="projects"
    )

    test_runs: Mapped[list[TestRun]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan"
    )


class TestRun(Base):
    __tablename__ = "test_runs"

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'queued', 'running', 'completed', 'failed')",
            name="ck_test_runs_status"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id"),
        nullable=False,
        index=True
    )

    status: Mapped[str] = mapped_column(
        String(20),
        server_default="pending",
        nullable=False
    )

    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    project: Mapped[Project] = relationship(
        back_populates="test_runs"
    )

    results: Mapped[list[TestResult]] = relationship(
        back_populates="test_run",
        cascade="all, delete-orphan"
    )


class TestResult(Base):
    __tablename__ = "test_results"

    __table_args__ = (
        CheckConstraint(
            "status IN ('passed', 'failed', 'warning', 'skipped', 'error')",
            name="ck_test_results_status"
        ),
        UniqueConstraint(
            "test_run_id",
            "category",
            "check_name",
            name="uq_test_results_check"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    test_run_id: Mapped[int] = mapped_column(
        ForeignKey("test_runs.id"),
        nullable=False,
        index=True
    )

    category: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    check_name: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20), nullable=False
    )

    details: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True
    )

    test_run: Mapped[TestRun] = relationship(
        back_populates="results"
    )
