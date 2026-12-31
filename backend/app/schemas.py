from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, ConfigDict, HttpUrl, StringConstraints, model_validator
from typing import Annotated, Literal


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

class UserDelete(BaseModel):
    password: str = Field(min_length=8, max_length=128)

class UserResponse(BaseModel):
    id: int
    email: EmailStr
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class Token(BaseModel):
    access_token: str
    token_type: str

class ProjectCreate(BaseModel):
    name: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=100
        )
    ]

    website_url: HttpUrl = Field(max_length=2048)

class ProjectUpdate(BaseModel):
    name: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=100
        )
    ] | None = None

    website_url: HttpUrl | None = Field(
        default=None,
        max_length=2048
    )

    @model_validator(mode="after")
    def reject_null_fields(self):
        for field in self.model_fields_set:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")

        return self

class ProjectResponse(BaseModel):
    id: int
    name: str
    website_url: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

TestRunStatus = Literal[
    "pending",
    "queued",
    "running",
    "completed",
    "failed"
]

TestResultStatus = Literal[
    "passed",
    "failed",
    "warning",
    "skipped",
    "error"
]

class TestRunResponse(BaseModel):
    id: int
    project_id: int
    status: TestRunStatus
    started_at: datetime | None
    completed_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class TestResultResponse(BaseModel):
    id: int
    test_run_id: int
    category: str
    check_name: str
    status: TestResultStatus
    details: dict | None

    model_config = ConfigDict(from_attributes=True)


class TestRunDetailResponse(TestRunResponse):
    results: list[TestResultResponse]