import pytest

from backend.app.models import TestRun as RunModel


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


def test_delete_project_with_test_runs(
    client, auth_headers, created_project, db_session
):

    project_id = created_project["id"]

    test_run = RunModel(
        project_id=project_id,
        status="pending"
    )

    db_session.add(test_run)
    db_session.commit()

    response = client.delete(
        f"/projects/{project_id}",
        headers=auth_headers
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Project contains test runs"

    read_response = client.get(
        f"/projects/{project_id}",
        headers=auth_headers
    )

    assert read_response.status_code == 200
    assert read_response.json() == created_project