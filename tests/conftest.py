
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from backend.app.main import app
from backend.app.database import Base, DATABASE_URL, get_db
from backend.app import models


# Configure isolated test database
TEST_DATABASE_URL = DATABASE_URL.set(
    database="webprobe_test"
)

test_engine = create_engine(TEST_DATABASE_URL)

TestingSessionLocal = sessionmaker(
    bind=test_engine,
    autoflush=False,
    autocommit=False
)


# Database session fixture
@pytest.fixture
def db_session():

    with test_engine.connect() as connection:
        database_name = connection.execute(
            text("SELECT current_database()")
        ).scalar_one()

        if database_name != "webprobe_test":
            raise RuntimeError("Unsafe test database")

    Base.metadata.create_all(bind=test_engine)

    db = TestingSessionLocal()

    try:
        yield db

    finally:
        db.close()
        Base.metadata.drop_all(bind=test_engine)


# FastAPI test client fixture
@pytest.fixture
def client(db_session):

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client

    finally:
        app.dependency_overrides.pop(get_db, None)


# Primary authenticated user fixture
@pytest.fixture
def auth_headers(client):

    credentials = {
        "email": "projectuser@example.com",
        "password": "WebProbe123!"
    }

    register_response = client.post(
        "/auth/register",
        json=credentials
    )

    assert register_response.status_code == 201

    login_response = client.post(
        "/auth/login",
        data={
            "username": credentials["email"],
            "password": credentials["password"]
        }
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    return {
        "Authorization": f"Bearer {token}"
    }


# Test project fixture
@pytest.fixture
def created_project(client, auth_headers):

    response = client.post(
        "/projects",
        headers=auth_headers,
        json={
            "name": "Test Project",
            "website_url": "https://example.com"
        }
    )

    assert response.status_code == 201

    return response.json()


# Secondary authenticated user fixture
@pytest.fixture
def second_user_headers(client):

    credentials = {
        "email": "seconduser@example.com",
        "password": "WebProbe123!"
    }

    register_response = client.post(
        "/auth/register",
        json=credentials
    )

    assert register_response.status_code == 201

    login_response = client.post(
        "/auth/login",
        data={
            "username": credentials["email"],
            "password": credentials["password"]
        }
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    return {
        "Authorization": f"Bearer {token}"
    }
