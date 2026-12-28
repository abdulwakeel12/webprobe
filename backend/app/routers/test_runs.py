from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.dependencies import (
    get_owned_project,
    get_owned_test_run
)
from backend.app.models import Project, TestRun
from backend.app.schemas import (
    TestRunResponse,
    TestRunDetailResponse
)
from backend.app.services.execution import execute_test_run
from backend.app.services.website_checks import run_website_checks

router = APIRouter(
    tags=["Test Runs"]
)

@router.post(
    "/projects/{project_id}/test-runs",
    response_model=TestRunResponse,
    status_code=status.HTTP_201_CREATED
)
def create_test_run(
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db)
):
    test_run = TestRun(
        project_id=project.id
    )

    db.add(test_run)
    db.commit()
    db.refresh(test_run)

    return test_run

@router.get(
    "/projects/{project_id}/test-runs",
    response_model=list[TestRunResponse]
)
def list_test_runs(
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db)
):
    test_runs = db.scalars(
        select(TestRun)
        .where(TestRun.project_id == project.id)
        .order_by(TestRun.id.desc())
    ).all()

    return test_runs

@router.get(
    "/test-runs/{run_id}",
    response_model=TestRunDetailResponse
)
def read_test_run(
    test_run: TestRun = Depends(get_owned_test_run)
):
    return test_run


@router.post(
    "/test-runs/{run_id}/execute",
    response_model=TestRunDetailResponse
)
def execute_run(
    test_run: TestRun = Depends(get_owned_test_run),
    db: Session = Depends(get_db)
):

    if test_run.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only pending test runs can be executed"
        )

    if test_run.project.website_url not in (
        "https://example.com",
        "https://example.com/"
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Website is not an allowed test target"
        )

    try:
        return execute_test_run(
            db,
            test_run,
            run_website_checks
        )

    except ValueError as exc:
        if str(exc) == "Only pending test runs can be started":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Test run has already been started"
            ) from exc

        raise
