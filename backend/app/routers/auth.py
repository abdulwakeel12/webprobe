from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.dependencies import (
    get_current_user,
    lock_user_for_write,
)
from backend.app.models import User, Project, TestRun
from backend.app.schemas import UserCreate, UserResponse, UserDelete, Token
from backend.app.security import (
    hash_password,
    verify_password,
    create_access_token,
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register_user(
    user_data: UserCreate,
    db: Session = Depends(get_db)
):
    existing_user = db.scalar(
        select(User).where(User.email == user_data.email)
    )

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered"
        )

    new_user = User(
        email=user_data.email,
        password_hash=hash_password(user_data.password)
    )

    db.add(new_user)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to register user due to a data conflict"
        )

    db.refresh(new_user)

    return new_user


@router.post("/login", response_model=Token)
def login_user(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    user = db.scalar(
        select(User).where(
            User.email == form_data.username
        )
    )

    if not user or not verify_password(
        form_data.password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    access_token = create_access_token(user.id)

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


@router.get("/me", response_model=UserResponse)
def read_current_user(
    current_user: User = Depends(get_current_user)
):
    return current_user



@router.delete(
    "/me",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_account(
    payload: UserDelete,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    current_user = lock_user_for_write(
        db,
        current_user.id
    )

    if not verify_password(
        payload.password,
        current_user.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Incorrect password"
        )

    active_run = db.scalar(
        select(TestRun.id)
        .join(Project, TestRun.project_id == Project.id)
        .where(
            Project.user_id == current_user.id,
            TestRun.status.in_(["queued", "running"])
        )
        .limit(1)
    )

    if active_run is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete account while a test is in progress"
        )

    db.delete(current_user)
    db.commit()

    return Response(
        status_code=status.HTTP_204_NO_CONTENT
    )
