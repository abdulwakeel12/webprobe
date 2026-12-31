import pytest
from backend.app.models import (
    User,
    Project,
    TestRun as RunModel,
    TestResult as ResultModel,
)
def test_health_endpoint(client):

    response = client.get("/health")

    assert response.status_code == 200


def test_register_user(client):

    response = client.post(
        "/auth/register",
        json={
            "email": "automated@example.com",
            "password": "WebProbe123!"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["email"] == "automated@example.com"
    assert "id" in data
    assert "password" not in data
    assert "password_hash" not in data

@pytest.fixture
def registered_user(client):

    credentials = {
        "email": "automated@example.com",
        "password": "WebProbe123!"
    }

    response = client.post(
        "/auth/register",
        json=credentials
    )

    assert response.status_code == 201

    return credentials

def test_duplicate_registration(client, registered_user):

    response = client.post(
        "/auth/register",
        json=registered_user
    )

    assert response.status_code == 409


def test_successful_login(client, registered_user):

    response = client.post(
        "/auth/login",
        data={
            "username": registered_user["email"],
            "password": registered_user["password"]
        }
    )

    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


def test_invalid_password(client, registered_user):

    response = client.post(
        "/auth/login",
        data={
            "username": registered_user["email"],
            "password": "WrongPassword"
        }
    )

    assert response.status_code == 401


def test_profile_without_token(client):

    response = client.get("/auth/me")

    assert response.status_code == 401


def test_profile_with_invalid_token(client):

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": "Bearer invalid-token"
        }
    )

    assert response.status_code == 401


def test_profile_with_valid_token(client, registered_user):

    login_response = client.post(
        "/auth/login",
        data={
            "username": registered_user["email"],
            "password": registered_user["password"]
        }
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200
    assert response.json()["email"] == registered_user["email"]
    assert "password_hash" not in response.json()


def test_delete_account(
    client, auth_headers, created_project,
    db_session, second_user_headers
):
    profile = client.get(
        "/auth/me",
        headers=auth_headers
    )

    user_id = profile.json()["id"]
    project_id = created_project["id"]

    test_run = RunModel(
        project_id=project_id,
        status="completed"
    )

    db_session.add(test_run)
    db_session.flush()

    result = ResultModel(
        test_run_id=test_run.id,
        category="availability",
        check_name="http_status",
        status="passed"
    )

    db_session.add(result)
    db_session.commit()

    run_id = test_run.id
    result_id = result.id

    response = client.request(
        "DELETE",
        "/auth/me",
        headers=auth_headers,
        json={"password": "WebProbe123!"}
    )

    assert response.status_code == 204
    assert response.content == b""

    db_session.expire_all()

    assert db_session.get(User, user_id) is None
    assert db_session.get(Project, project_id) is None
    assert db_session.get(RunModel, run_id) is None
    assert db_session.get(ResultModel, result_id) is None

    profile = client.get(
        "/auth/me",
        headers=auth_headers
    )

    assert profile.status_code == 401

    other_profile = client.get(
        "/auth/me",
        headers=second_user_headers
    )

    assert other_profile.status_code == 200


def test_delete_account_wrong_password(
    client, auth_headers
):
    response = client.request(
        "DELETE",
        "/auth/me",
        headers=auth_headers,
        json={"password": "WrongPassword"}
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Incorrect password"

    profile = client.get(
        "/auth/me",
        headers=auth_headers
    )

    assert profile.status_code == 200


def test_delete_account_without_token(client):

    response = client.request(
        "DELETE",
        "/auth/me",
        json={"password": "WebProbe123!"}
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    "run_status",
    ["queued", "running"]
)
def test_reject_account_deletion_with_active_test(
    client, auth_headers, created_project,
    db_session, run_status
):
    test_run = RunModel(
        project_id=created_project["id"],
        status=run_status
    )

    db_session.add(test_run)
    db_session.commit()

    response = client.request(
        "DELETE",
        "/auth/me",
        headers=auth_headers,
        json={"password": "WebProbe123!"}
    )

    assert response.status_code == 409

    assert response.json()["detail"] == (
        "Cannot delete account while a test is in progress"
    )

    profile = client.get(
        "/auth/me",
        headers=auth_headers
    )

    assert profile.status_code == 200
