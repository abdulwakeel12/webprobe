
from kombu.exceptions import OperationalError
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.dependencies import (
    get_current_user,
    get_owned_project,
    get_owned_test_run,
    lock_user_for_write,
)
from backend.app.models import Project, TestRun, User
from backend.app.schemas import (
    TestRunResponse,
    TestRunDetailResponse,
)
from backend.app.services.execution import queue_test_run
from backend.app.services.url_security import validate_public_url
from backend.app.tasks import execute_website_test


router = APIRouter(
    tags=["Test Runs"]
)


@router.post(
    "/projects/{project_id}/test-runs",
    response_model=TestRunResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_test_run(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lock_user_for_write(db, current_user.id)

    project = get_owned_project(
        project_id=project_id,
        current_user=current_user,
        db=db,
    )

    test_run = TestRun(
        project_id=project.id
    )

    db.add(test_run)
    db.commit()
    db.refresh(test_run)

    return test_run


@router.get(
    "/projects/{project_id}/test-runs",
    response_model=list[TestRunResponse],
)
def list_test_runs(
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
):
    test_runs = db.scalars(
        select(TestRun)
        .where(TestRun.project_id == project.id)
        .order_by(TestRun.id.desc())
    ).all()

    return test_runs


@router.get(
    "/test-runs/{run_id}",
    response_model=TestRunDetailResponse,
)
def read_test_run(
    test_run: TestRun = Depends(get_owned_test_run),
):
    return test_run


@router.post(
    "/test-runs/{run_id}/execute",
    response_model=TestRunResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def execute_run(
    run_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lock_user_for_write(db, current_user.id)

    test_run = get_owned_test_run(
        run_id=run_id,
        current_user=current_user,
        db=db,
    )

    if test_run.status != "pending":
        raise HTTPException(
            status_code=409,
            detail="Only pending test runs can be executed",
        )

    active_run = db.scalar(
        select(TestRun.id)
        .where(
            TestRun.project_id == test_run.project_id,
            TestRun.status.in_(["queued", "running"]),
        )
        .limit(1)
    )

    if active_run is not None:
        raise HTTPException(
            status_code=409,
            detail="A test is already in progress for this project",
        )

    try:
        validate_public_url(test_run.project.website_url)

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    try:
        queue_test_run(db, test_run)

    except ValueError as exc:
        raise HTTPException(
            status_code=409,
            detail="Test run has already been queued or started",
        ) from exc

    response = TestRunResponse(
        id=test_run.id,
        project_id=test_run.project_id,
        status="queued",
        started_at=test_run.started_at,
        completed_at=test_run.completed_at,
    )

    try:
        execute_website_test.delay(test_run.id)

    except OperationalError as exc:

        db.execute(
            update(TestRun)
            .where(
                TestRun.id == test_run.id,
                TestRun.status == "queued",
            )
            .values(status="pending")
        )

        db.commit()

        raise HTTPException(
            status_code=503,
            detail="Task queue is temporarily unavailable",
        ) from exc

    return response
