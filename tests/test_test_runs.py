from backend.app.models import TestRun as RunModel
from backend.app.models import TestResult as ResultModel
from backend.app.services import website_checks
from backend.app.services.browser_checks import skipped_browser_checks
from backend.app.services.tls_checks import NAMES
from backend.app.services.check_results import result
import pytest

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from backend.app.database import get_db
from backend.app.main import app



@pytest.fixture(autouse=True)
def isolate_phase8_network(monkeypatch):
    from backend.app.services import url_security

    def mock_getaddrinfo(host, port, *args, **kwargs):
        addresses = {
            "example.com": "93.184.216.34",
            "google.com": "142.250.190.14",
            "127.0.0.1": "127.0.0.1",
            "192.168.1.1": "192.168.1.1",
            "10.0.0.1": "10.0.0.1",
        }
        if host not in addresses:
            raise OSError("Unknown test hostname")
        return [(url_security.socket.AF_INET,
                 url_security.socket.SOCK_STREAM, 6, "",
                 (addresses[host], port))]

    monkeypatch.setattr(url_security.socket, "getaddrinfo", mock_getaddrinfo)
    monkeypatch.setattr(website_checks, "run_browser_checks", lambda url: skipped_browser_checks("mock"))
    monkeypatch.setattr(website_checks, "run_tls_checks", lambda url: [result("ssl_https", n, "skipped") for n in NAMES])


def test_create_test_run(client, auth_headers, created_project, db_session):

    project_id = created_project["id"]

    response = client.post(
        f"/projects/{project_id}/test-runs",
        headers=auth_headers
    )

    assert response.status_code == 201

    data = response.json()

    assert data["project_id"] == project_id
    assert data["status"] == "pending"
    assert data["started_at"] is None
    assert data["completed_at"] is None

    # Verify database persistence
    test_run = db_session.get(RunModel, data["id"])

    assert test_run is not None
    assert test_run.project_id == project_id
    assert test_run.status == "pending"

def test_list_test_runs(client, auth_headers, created_project):

    project_id = created_project["id"]
    url = f"/projects/{project_id}/test-runs"

    first = client.post(url, headers=auth_headers)
    second = client.post(url, headers=auth_headers)

    assert first.status_code == 201
    assert second.status_code == 201

    response = client.get(
        url,
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 2
    assert data[0] == second.json()
    assert data[1] == first.json()

def test_list_empty_test_runs(
    client, auth_headers, created_project
):

    project_id = created_project["id"]

    response = client.get(
        f"/projects/{project_id}/test-runs",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json() == []

def test_read_test_run(client, auth_headers, created_project):

    project_id = created_project["id"]

    create_response = client.post(
        f"/projects/{project_id}/test-runs",
        headers=auth_headers
    )

    assert create_response.status_code == 201

    created_run = create_response.json()
    run_id = created_run["id"]

    response = client.get(
        f"/test-runs/{run_id}",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json() == {
        **created_run,
        "results": []
    }

def test_create_test_run_for_another_users_project(
    client, created_project, second_user_headers
):

    project_id = created_project["id"]

    response = client.post(
        f"/projects/{project_id}/test-runs",
        headers=second_user_headers
    )

    assert response.status_code == 404

def test_list_another_users_test_runs(
    client, created_project, second_user_headers
):

    project_id = created_project["id"]

    response = client.get(
        f"/projects/{project_id}/test-runs",
        headers=second_user_headers
    )

    assert response.status_code == 404

def test_read_another_users_test_run(
    client, auth_headers, created_project,
    second_user_headers
):

    project_id = created_project["id"]

    create_response = client.post(
        f"/projects/{project_id}/test-runs",
        headers=auth_headers
    )

    assert create_response.status_code == 201

    run_id = create_response.json()["id"]

    response = client.get(
        f"/test-runs/{run_id}",
        headers=second_user_headers
    )

    assert response.status_code == 404

def test_create_test_run_nonexistent_project(client, auth_headers):

    response = client.post(
        "/projects/9999/test-runs",
        headers=auth_headers
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Project not found"


def test_list_test_runs_nonexistent_project(client, auth_headers):

    response = client.get(
        "/projects/9999/test-runs",
        headers=auth_headers
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Project not found"


def test_read_nonexistent_test_run(client, auth_headers):

    response = client.get(
        "/test-runs/9999",
        headers=auth_headers
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Test run not found"

def test_create_test_run_without_token(client, created_project):

    response = client.post(
        f"/projects/{created_project['id']}/test-runs"
    )

    assert response.status_code == 401


def test_list_test_runs_without_token(client, created_project):

    response = client.get(
        f"/projects/{created_project['id']}/test-runs"
    )

    assert response.status_code == 401


def test_read_test_run_without_token(
    client, auth_headers, created_project
):

    create_response = client.post(
        f"/projects/{created_project['id']}/test-runs",
        headers=auth_headers
    )

    assert create_response.status_code == 201

    run_id = create_response.json()["id"]

    response = client.get(
        f"/test-runs/{run_id}"
    )

    assert response.status_code == 401

def test_read_test_run_with_results(
    client, auth_headers, created_project, db_session
):

    create_response = client.post(
        f"/projects/{created_project['id']}/test-runs",
        headers=auth_headers
    )

    assert create_response.status_code == 201

    run_id = create_response.json()["id"]

    # Insert a sample test result
    test_result = ResultModel(
        test_run_id=run_id,
        category="availability",
        check_name="http_status",
        status="passed",
        details={"status_code": 200}
    )

    db_session.add(test_result)
    db_session.commit()
    db_session.refresh(test_result)

    # Retrieve the test run
    response = client.get(
        f"/test-runs/{run_id}",
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["results"]) == 1

    result = data["results"][0]

    assert result["id"] == test_result.id
    assert result["test_run_id"] == run_id
    assert result["category"] == "availability"
    assert result["check_name"] == "http_status"
    assert result["status"] == "passed"
    assert result["details"] == {"status_code": 200}



def test_execute_test_run(
    client, auth_headers, created_project, monkeypatch, inline_worker
):
    def mock_check(url):
        return {
            "category": "availability",
            "check_name": "http_status",
            "status": "passed",
            "details": {
                "status_code": 200,
                "response_time_ms": 250.0,
                "redirect_location": None
            }
        }

    monkeypatch.setattr(
        website_checks,
        "check_http_status",
        mock_check
    )

    project_id = created_project["id"]

    response = client.post(
        f"/projects/{project_id}/test-runs",
        headers=auth_headers
    )

    assert response.status_code == 201
    run_id = response.json()["id"]

    response = client.post(
        f"/test-runs/{run_id}/execute",
        headers=auth_headers
    )

    assert response.status_code == 202
    assert response.json()["status"] == "queued"
    response = client.get(f"/test-runs/{run_id}", headers=auth_headers)
    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "completed"
    assert data["started_at"] is not None
    assert data["completed_at"] is not None
    assert len(data["results"]) == 25

    results = {
        result["check_name"]: result
        for result in data["results"]
    }

    http_result = results["http_status"]

    assert http_result["category"] == "availability"
    assert http_result["status"] == "passed"
    assert http_result["test_run_id"] == run_id
    assert http_result["details"]["status_code"] == 200

    performance_result = results["response_time"]

    assert performance_result["category"] == "performance"
    assert performance_result["status"] == "passed"
    assert performance_result["test_run_id"] == run_id
    assert performance_result["details"]["response_time_ms"] == 250.0

    redirect_result = http_result["details"]["redirect"]
    assert redirect_result["category"] == "availability"
    assert redirect_result["status"] == "passed"
    assert redirect_result["details"] == {
        "status_code": 200,
        "redirect_location": None
    }

    response = client.get(
        f"/test-runs/{run_id}",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json() == data


def test_execute_completed_run(
    client, auth_headers, created_project, monkeypatch, inline_worker
):
    def mock_check(url):
        return {
            "category": "availability",
            "check_name": "http_status",
            "status": "passed",
            "details": {
                "status_code": 200,
                "response_time_ms": 250.0,
                "redirect_location": None
            }
        }

    monkeypatch.setattr(
        website_checks,
        "check_http_status",
        mock_check
    )

    project_id = created_project["id"]

    response = client.post(
        f"/projects/{project_id}/test-runs",
        headers=auth_headers
    )

    assert response.status_code == 201
    run_id = response.json()["id"]

    response = client.post(
        f"/test-runs/{run_id}/execute",
        headers=auth_headers
    )

    assert response.status_code == 202
    assert response.json()["status"] == "queued"
    response = client.get(f"/test-runs/{run_id}", headers=auth_headers)
    assert response.status_code == 200

    response = client.post(
        f"/test-runs/{run_id}/execute",
        headers=auth_headers
    )

    assert response.status_code == 409

    response = client.get(
        f"/test-runs/{run_id}",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    assert len(response.json()["results"]) == 25

    assert {
        result["check_name"]
        for result in response.json()["results"]
    } == {"http_status", "response_time", "connection_failure", "timeout", *NAMES, *(r["check_name"] for r in skipped_browser_checks("mock"))}


def test_execute_run_without_token(
    client, auth_headers, created_project
):
    response = client.post(
        f"/projects/{created_project['id']}/test-runs",
        headers=auth_headers
    )
    assert response.status_code == 201
    run_id = response.json()["id"]

    response = client.post(
        f"/test-runs/{run_id}/execute"
    )

    assert response.status_code == 401


def test_execute_another_users_run(
    client, auth_headers, created_project,
    second_user_headers
):
    response = client.post(
        f"/projects/{created_project['id']}/test-runs",
        headers=auth_headers
    )
    assert response.status_code == 201
    run_id = response.json()["id"]

    response = client.post(
        f"/test-runs/{run_id}/execute",
        headers=second_user_headers
    )

    assert response.status_code == 404

    response = client.get(
        f"/test-runs/{run_id}",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json()["status"] == "pending"


def test_execute_nonexistent_run(client, auth_headers):
    response = client.post(
        "/test-runs/999999/execute",
        headers=auth_headers
    )

    assert response.status_code == 404


@pytest.mark.parametrize("target", ["http://127.0.0.1", "http://192.168.1.1", "http://10.0.0.1"])
def test_execute_unsupported_website(client, auth_headers, monkeypatch, target):
    def unexpected_task(run_id):
        pytest.fail("Unsafe website must not be queued")

    monkeypatch.setattr(tasks.execute_website_test, "delay", unexpected_task)
    response = client.post("/projects", headers=auth_headers, json={
        "name": "Unsafe Website", "website_url": target,
    })
    assert response.status_code == 201
    project_id = response.json()["id"]
    response = client.post(f"/projects/{project_id}/test-runs", headers=auth_headers)
    assert response.status_code == 201
    run_id = response.json()["id"]
    response = client.post(f"/test-runs/{run_id}/execute", headers=auth_headers)
    assert response.status_code == 400
    assert "Non-public IP" in response.json()["detail"]
    response = client.get(f"/test-runs/{run_id}", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["status"] == "pending"
    assert response.json()["results"] == []


def test_execute_public_website(client, auth_headers, monkeypatch):
    published = []
    monkeypatch.setattr(tasks.execute_website_test, "delay", published.append)
    response = client.post("/projects", headers=auth_headers, json={
        "name": "Public Website", "website_url": "https://google.com",
    })
    assert response.status_code == 201
    project_id = response.json()["id"]
    response = client.post(f"/projects/{project_id}/test-runs", headers=auth_headers)
    assert response.status_code == 201
    run_id = response.json()["id"]
    response = client.post(f"/test-runs/{run_id}/execute", headers=auth_headers)
    assert response.status_code == 202
    assert response.json()["status"] == "queued"
    assert published == [run_id]


def test_execute_run_with_failed_check(
    client, auth_headers, created_project, monkeypatch, inline_worker
):
    def mock_check(url):
        return {
            "category": "availability",
            "check_name": "http_status",
            "status": "failed",
            "details": {"status_code": 500}
        }

    monkeypatch.setattr(
        website_checks,
        "check_http_status",
        mock_check
    )

    response = client.post(
        f"/projects/{created_project['id']}/test-runs",
        headers=auth_headers
    )

    assert response.status_code == 201
    run_id = response.json()["id"]

    response = client.post(
        f"/test-runs/{run_id}/execute",
        headers=auth_headers
    )

    assert response.status_code == 202
    assert response.json()["status"] == "queued"
    response = client.get(f"/test-runs/{run_id}", headers=auth_headers)
    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "completed"
    assert len(data["results"]) == 25

    results = {
        result["check_name"]: result
        for result in data["results"]
    }

    http_result = results["http_status"]
    assert http_result["category"] == "availability"
    assert http_result["status"] == "failed"
    assert http_result["test_run_id"] == run_id
    assert http_result["details"]["status_code"] == 500

    performance_result = results["response_time"]
    assert performance_result["category"] == "performance"
    assert performance_result["status"] == "skipped"
    assert performance_result["test_run_id"] == run_id
    assert performance_result["details"]["response_time_ms"] is None

    redirect_result = http_result["details"]["redirect"]
    assert redirect_result["category"] == "availability"
    assert redirect_result["status"] == "skipped"
    assert redirect_result["details"] == {
        "status_code": 500,
        "redirect_location": None
    }


import pytest
from sqlalchemy.orm import sessionmaker
from backend.app import tasks


@pytest.fixture
def inline_worker(monkeypatch, db_session):
    monkeypatch.setattr(tasks, "SessionLocal", sessionmaker(bind=db_session.get_bind()))
    def execute_inline(run_id):
        tasks.execute_website_test.run(run_id)
        db_session.expire_all()
    monkeypatch.setattr(tasks.execute_website_test, "delay", execute_inline)


@pytest.mark.parametrize(
    "active_status",
    ["queued", "running"]
)
def test_reject_overlapping_test_runs(
    client, auth_headers, created_project,
    db_session, monkeypatch, active_status
):
    project_id = created_project["id"]

    published = []

    monkeypatch.setattr(
        tasks.execute_website_test,
        "delay",
        published.append
    )

    active_run = RunModel(
        project_id=project_id,
        status=active_status
    )

    pending_run = RunModel(
        project_id=project_id,
        status="pending"
    )

    db_session.add_all([
        active_run,
        pending_run
    ])

    db_session.commit()

    active_id = active_run.id
    pending_id = pending_run.id

    response = client.post(
        f"/test-runs/{pending_id}/execute",
        headers=auth_headers
    )

    assert response.status_code == 409

    assert response.json()["detail"] == (
        "A test is already in progress for this project"
    )

    db_session.expire_all()

    assert db_session.get(
        RunModel, active_id
    ).status == active_status

    assert db_session.get(
        RunModel, pending_id
    ).status == "pending"

    assert published == []


def test_concurrent_execution_requests(
    client, auth_headers, created_project,
    db_session, monkeypatch
):
    project_id = created_project["id"]

    first_run = RunModel(project_id=project_id)
    second_run = RunModel(project_id=project_id)

    db_session.add_all([first_run, second_run])
    db_session.commit()

    run_ids = [first_run.id, second_run.id]

    published = []

    monkeypatch.setattr(
        tasks.execute_website_test,
        "delay",
        published.append
    )

    SessionFactory = sessionmaker(
        bind=db_session.get_bind()
    )

    def independent_db():
        with SessionFactory() as session:
            yield session

    previous_override = app.dependency_overrides[get_db]

    barrier = Barrier(2)

    def execute(run_id):
        barrier.wait(timeout=10)

        return client.post(
            f"/test-runs/{run_id}/execute",
            headers=auth_headers
        )

    app.dependency_overrides[get_db] = independent_db

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            responses = list(
                executor.map(execute, run_ids)
            )
    finally:
        app.dependency_overrides[get_db] = previous_override

    status_codes = sorted(
        response.status_code
        for response in responses
    )

    assert status_codes == [202, 409]
    assert len(published) == 1

    db_session.expire_all()

    statuses = sorted(
        db_session.get(RunModel, run_id).status
        for run_id in run_ids
    )

    assert statuses == ["pending", "queued"]
