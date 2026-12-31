
from fastapi import APIRouter, Depends, status, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.dependencies import (
    get_current_user,
    get_owned_project,
    lock_user_for_write,
)
from backend.app.models import Project, User, TestRun
from backend.app.schemas import ProjectCreate, ProjectResponse, ProjectUpdate


router = APIRouter(
    prefix="/projects",
    tags=["Projects"]
)


@router.post(
    "",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED
)
def create_project(
    payload: ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    lock_user_for_write(db, current_user.id)

    project = Project(
        name=payload.name,
        website_url=str(payload.website_url),
        user_id=current_user.id
    )

    db.add(project)
    db.commit()
    db.refresh(project)

    return project


@router.get(
    "",
    response_model=list[ProjectResponse]
)
def list_projects(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    projects = db.scalars(
        select(Project)
        .where(Project.user_id == current_user.id)
        .order_by(Project.id.desc())
    ).all()

    return projects


@router.get(
    "/{project_id}",
    response_model=ProjectResponse
)
def read_project(
    project: Project = Depends(get_owned_project)
):
    return project


@router.patch(
    "/{project_id}",
    response_model=ProjectResponse
)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    lock_user_for_write(db, current_user.id)

    project = get_owned_project(
        project_id=project_id,
        current_user=current_user,
        db=db
    )

    update_data = payload.model_dump(
        exclude_unset=True,
        mode="json"
    )

    for field, value in update_data.items():
        setattr(project, field, value)

    db.commit()
    db.refresh(project)

    return project


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_project(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    lock_user_for_write(db, current_user.id)

    project = get_owned_project(
        project_id=project_id,
        current_user=current_user,
        db=db
    )

    active_run = db.scalar(
        select(TestRun.id)
        .where(
            TestRun.project_id == project.id,
            TestRun.status.in_(["queued", "running"])
        )
        .limit(1)
    )

    if active_run is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete project while a test is in progress"
        )

    db.delete(project)
    db.commit()

    return Response(
        status_code=status.HTTP_204_NO_CONTENT
    )
