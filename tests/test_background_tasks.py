
import pytest
from kombu.exceptions import OperationalError
from sqlalchemy.orm import sessionmaker

from backend.app import tasks
from backend.app.models import TestRun as RunModel
from backend.app.services.execution import queue_test_run
from backend.app.services import url_security


@pytest.fixture(autouse=True)
def mock_public_dns(monkeypatch):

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

        return [
            (
                url_security.socket.AF_INET,
                url_security.socket.SOCK_STREAM,
                6,
                "",
                (addresses[host], port),
            )
        ]

    monkeypatch.setattr(
        url_security.socket,
        "getaddrinfo",
        mock_getaddrinfo,
    )


@pytest.fixture
def run_id(client, auth_headers, created_project):
    response = client.post(
        f"/projects/{created_project['id']}/test-runs",
        headers=auth_headers,
    )

    assert response.status_code == 201

    return response.json()["id"]


@pytest.fixture
def isolated_worker(monkeypatch, db_session):
    monkeypatch.setattr(
        tasks,
        "SessionLocal",
        sessionmaker(bind=db_session.get_bind()),
    )


def test_queue_run(client, auth_headers, run_id, monkeypatch):
    published = []

    monkeypatch.setattr(
        tasks.execute_website_test,
        "delay",
        published.append,
    )

    response = client.post(
        f"/test-runs/{run_id}/execute",
        headers=auth_headers,
    )

    assert response.status_code == 202
    assert response.json()["status"] == "queued"
    assert published == [run_id]

    data = client.get(
        f"/test-runs/{run_id}",
        headers=auth_headers,
    ).json()

    assert data["status"] == "queued"
    assert data["results"] == []


def test_duplicate_queue_request(
    client, auth_headers, run_id, monkeypatch
):
    published = []

    monkeypatch.setattr(
        tasks.execute_website_test,
        "delay",
        published.append,
    )

    url = f"/test-runs/{run_id}/execute"

    assert client.post(
        url, headers=auth_headers
    ).status_code == 202

    assert client.post(
        url, headers=auth_headers
    ).status_code == 409

    assert published == [run_id]


def test_broker_unavailable(
    client, auth_headers, run_id, monkeypatch
):
    def unavailable(run_id):
        raise OperationalError("Broker unavailable")

    monkeypatch.setattr(
        tasks.execute_website_test,
        "delay",
        unavailable,
    )

    assert client.post(
        f"/test-runs/{run_id}/execute",
        headers=auth_headers,
    ).status_code == 503

    assert client.get(
        f"/test-runs/{run_id}",
        headers=auth_headers,
    ).json()["status"] == "pending"


def test_worker_completes_queued_run(
    db_session, run_id, isolated_worker, monkeypatch
):
    run = db_session.get(RunModel, run_id)

    queue_test_run(db_session, run)

    calls = []

    def checks(db, test_run):
        assert test_run.status == "running"
        calls.append(test_run.id)

    monkeypatch.setattr(
        tasks,
        "run_website_checks",
        checks,
    )

    tasks.execute_website_test.run(run_id)

    db_session.refresh(run)

    assert run.status == "completed"
    assert run.started_at is not None
    assert run.completed_at is not None

    tasks.execute_website_test.run(run_id)

    assert calls == [run_id]


def test_worker_failure(
    db_session, run_id, isolated_worker, monkeypatch
):
    run = db_session.get(RunModel, run_id)

    queue_test_run(db_session, run)

    def checks(db, test_run):
        raise RuntimeError("Execution failed")

    monkeypatch.setattr(
        tasks,
        "run_website_checks",
        checks,
    )

    with pytest.raises(RuntimeError):
        tasks.execute_website_test.run(run_id)

    db_session.refresh(run)

    assert run.status == "failed"
    assert run.completed_at is not None


def test_worker_ignores_pending_run(
    db_session, run_id, isolated_worker, monkeypatch
):
    def checks(db, test_run):
        pytest.fail("Pending run must not execute")

    monkeypatch.setattr(
        tasks,
        "run_website_checks",
        checks,
    )

    tasks.execute_website_test.run(run_id)

    assert db_session.get(
        RunModel, run_id
    ).status == "pending"


def test_worker_ignores_missing_run(
    isolated_worker, run_id
):
    tasks.execute_website_test.run(999999)


@pytest.mark.parametrize(
    "target",
    [
        "http://127.0.0.1",
        "http://192.168.1.1",
        "http://10.0.0.1",
    ],
)
def test_worker_rejects_changed_target(
    db_session,
    run_id,
    isolated_worker,
    monkeypatch,
    target,
):
    run = db_session.get(RunModel, run_id)

    queue_test_run(db_session, run)

    run.project.website_url = target

    db_session.commit()

    def checks(db, test_run):
        pytest.fail("Unsafe website must not execute")

    monkeypatch.setattr(
        tasks,
        "run_website_checks",
        checks,
    )

    with pytest.raises(
        ValueError,
        match="Non-public IP addresses are not allowed",
    ):
        tasks.execute_website_test.run(run_id)

    db_session.refresh(run)

    assert run.status == "failed"
    assert run.completed_at is not None


def test_worker_accepts_public_target(
    db_session,
    run_id,
    isolated_worker,
    monkeypatch,
):
    run = db_session.get(RunModel, run_id)

    run.project.website_url = "https://google.com"

    db_session.commit()

    queue_test_run(db_session, run)

    calls = []

    def checks(db, test_run):
        calls.append(test_run.project.website_url)

    monkeypatch.setattr(
        tasks,
        "run_website_checks",
        checks,
    )

    tasks.execute_website_test.run(run_id)

    db_session.refresh(run)

    assert run.status == "completed"
    assert calls == ["https://google.com"]
