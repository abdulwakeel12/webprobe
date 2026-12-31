
from datetime import datetime, timezone
from collections.abc import Callable
from sqlalchemy.orm import Session
from sqlalchemy import select, update

from backend.app.models import TestRun, TestResult


class RunClaimError(ValueError):
    pass


def queue_test_run(db: Session, test_run: TestRun) -> TestRun:

    statement = (
        update(TestRun)
        .where(
            TestRun.id == test_run.id,
            TestRun.status == "pending"
        )
        .values(
            status="queued"
        )
    )

    result = db.execute(statement)

    if result.rowcount != 1:
        db.rollback()
        raise ValueError("Only pending test runs can be queued")

    db.commit()
    db.refresh(test_run)

    return test_run


def start_test_run(db: Session, test_run: TestRun, expected_status: str = "pending") -> TestRun:
    statement = update(TestRun).where(TestRun.id == test_run.id, TestRun.status == expected_status).values(status="running", started_at=datetime.now(timezone.utc))
    result = db.execute(statement)
    if result.rowcount != 1:
        db.rollback()
        raise RunClaimError(f"Only {expected_status} test runs can be started")
    db.commit()
    db.refresh(test_run)
    return test_run




def complete_test_run(db: Session, test_run: TestRun) -> TestRun:

    statement = (
        update(TestRun)
        .where(
            TestRun.id == test_run.id,
            TestRun.status == "running"
        )
        .values(
            status="completed",
            completed_at=datetime.now(timezone.utc)
        )
    )

    result = db.execute(statement)

    if result.rowcount != 1:
        db.rollback()
        raise ValueError("Only running test runs can be completed")

    previous_runs = db.scalars(
        select(TestRun).where(
            TestRun.project_id == test_run.project_id,
            TestRun.id != test_run.id,
            TestRun.status.in_(["completed", "failed"])
        )
    ).all()

    for previous_run in previous_runs:
        db.delete(previous_run)

    db.commit()
    db.refresh(test_run)

    return test_run


def fail_test_run(db: Session, test_run: TestRun) -> TestRun:

    statement = (
        update(TestRun)
        .where(
            TestRun.id == test_run.id,
            TestRun.status == "running"
        )
        .values(
            status="failed",
            completed_at=datetime.now(timezone.utc)
        )
    )

    result = db.execute(statement)

    if result.rowcount != 1:
        db.rollback()
        raise ValueError("Only running test runs can be failed")

    db.commit()
    db.refresh(test_run)

    return test_run


def execute_test_run(db: Session, test_run: TestRun, run_checks: Callable[[Session, TestRun], None], expected_status: str = "pending") -> TestRun:
    start_test_run(db, test_run, expected_status)
    try:
        run_checks(db, test_run)
        return complete_test_run(db, test_run)
    except Exception:
        db.rollback()
        fail_test_run(db, test_run)
        raise


def save_test_result(
    db: Session,
    test_run: TestRun,
    category: str,
    check_name: str,
    status: str,
    details: dict | None = None
) -> TestResult:

    if test_run.status != "running":
        raise ValueError("Results require a running test run")

    result = TestResult(
        test_run_id=test_run.id,
        category=category,
        check_name=check_name,
        status=status,
        details=details
)

    db.add(result)

    return result
