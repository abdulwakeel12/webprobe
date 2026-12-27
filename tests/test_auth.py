import pytest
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