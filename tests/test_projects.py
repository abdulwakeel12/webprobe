import pytest

from backend.app.models import (
    Project,
    TestRun as RunModel,
    TestResult as ResultModel,
)
def test_create_project(client, auth_headers):

    response = client.post(
        "/projects",
        headers=auth_headers,
        json={
            "name": "Test Project",
            "website_url": "https://example.com"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == "Test Project"
    assert data["website_url"] == "https://example.com/"
    assert "id" in data
    assert "created_at" in data


def test_create_project_invalid_url(client, auth_headers):

    response = client.post(
        "/projects",
        headers=auth_headers,
        json={
            "name": "Test Project",
            "website_url": "invalid-url"
        }
    )

    assert response.status_code == 422


def test_create_project_empty_name(client, auth_headers):

    response = client.post(
        "/projects",
        headers=auth_headers,
        json={
            "name": "",
            "website_url": "https://example.com"
        }
    )

    assert response.status_code == 422


def test_create_project_without_token(client):

    response = client.post(
        "/projects",
        json={
            "name": "Test Project",
            "website_url": "https://example.com"
        }
    )

    assert response.status_code == 401


def test_list_projects(client, auth_headers, created_project):

    response = client.get(
        "/projects",
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["id"] == created_project["id"]
    assert data[0]["name"] == created_project["name"]


def test_read_project(client, auth_headers, created_project):

    project_id = created_project["id"]

    response = client.get(
        f"/projects/{project_id}",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json() == created_project


def test_read_nonexistent_project(client, auth_headers):

    response = client.get(
        "/projects/9999",
        headers=auth_headers
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Project not found"


def test_update_project(client, auth_headers, created_project):

    project_id = created_project["id"]

    response = client.patch(
        f"/projects/{project_id}",
        headers=auth_headers,
        json={
            "name": "Updated Project"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == project_id
    assert data["name"] == "Updated Project"
    assert data["website_url"] == created_project["website_url"]

    read_response = client.get(
        f"/projects/{project_id}",
        headers=auth_headers
    )

    assert read_response.status_code == 200
    assert read_response.json()["name"] == "Updated Project"


def test_update_project_invalid_url(
    client, auth_headers, created_project
):

    response = client.patch(
        f"/projects/{created_project['id']}",
        headers=auth_headers,
        json={
            "website_url": "invalid-url"
        }
    )

    assert response.status_code == 422


def test_update_project_null_name(
    client, auth_headers, created_project
):

    response = client.patch(
        f"/projects/{created_project['id']}",
        headers=auth_headers,
        json={
            "name": None
        }
    )

    assert response.status_code == 422


def test_delete_project(client, auth_headers, created_project):

    project_id = created_project["id"]

    response = client.delete(
        f"/projects/{project_id}",
        headers=auth_headers
    )

    assert response.status_code == 204
    assert response.content == b""

    read_response = client.get(
        f"/projects/{project_id}",
        headers=auth_headers
    )

    assert read_response.status_code == 404

    list_response = client.get(
        "/projects",
        headers=auth_headers
    )

    assert list_response.status_code == 200
    assert list_response.json() == []


def test_delete_nonexistent_project(client, auth_headers):

    response = client.delete(
        "/projects/9999",
        headers=auth_headers
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Project not found"


def test_list_projects_isolation(
    client, created_project, second_user_headers
):

    response = client.get(
        "/projects",
        headers=second_user_headers
    )

    assert response.status_code == 200
    assert response.json() == []


def test_read_another_users_project(
    client, created_project, second_user_headers
):

    response = client.get(
        f"/projects/{created_project['id']}",
        headers=second_user_headers
    )

    assert response.status_code == 404


def test_update_another_users_project(
    client, auth_headers, created_project,
    second_user_headers
):

    response = client.patch(
        f"/projects/{created_project['id']}",
        headers=second_user_headers,
        json={"name": "Unauthorized Update"}
    )

    assert response.status_code == 404

    owner_response = client.get(
        f"/projects/{created_project['id']}",
        headers=auth_headers
    )

    assert owner_response.status_code == 200
    assert owner_response.json() == created_project


def test_delete_another_users_project(
    client, auth_headers, created_project,
    second_user_headers
):

    response = client.delete(
        f"/projects/{created_project['id']}",
        headers=second_user_headers
    )

    assert response.status_code == 404

    owner_response = client.get(
        f"/projects/{created_project['id']}",
        headers=auth_headers
    )

    assert owner_response.status_code == 200
    assert owner_response.json() == created_project



@pytest.mark.parametrize(
    "run_status",
    ["pending", "completed", "failed"]
)
def test_delete_project_with_test_runs(
    client, auth_headers, created_project,
    db_session, run_status
):
    project_id = created_project["id"]

    test_run = RunModel(
        project_id=project_id,
        status=run_status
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

    response = client.delete(
        f"/projects/{project_id}",
        headers=auth_headers
    )

    assert response.status_code == 204
    assert response.content == b""

    db_session.expire_all()

    assert db_session.get(Project, project_id) is None
    assert db_session.get(RunModel, run_id) is None
    assert db_session.get(ResultModel, result_id) is None

    read_response = client.get(
        f"/projects/{project_id}",
        headers=auth_headers
    )

    assert read_response.status_code == 404


@pytest.mark.parametrize(
    "run_status",
    ["queued", "running"]
)
def test_reject_deletion_with_active_test(
    client, auth_headers, created_project,
    db_session, run_status
):
    project_id = created_project["id"]

    test_run = RunModel(
        project_id=project_id,
        status=run_status
    )

    db_session.add(test_run)
    db_session.commit()

    run_id = test_run.id

    response = client.delete(
        f"/projects/{project_id}",
        headers=auth_headers
    )

    assert response.status_code == 409

    assert response.json()["detail"] == (
        "Cannot delete project while a test is in progress"
    )

    db_session.expire_all()

    assert db_session.get(Project, project_id) is not None
    assert db_session.get(RunModel, run_id) is not None
