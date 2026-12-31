import pytest

from backend.app.models import Project

from sqlalchemy.orm import Session

from backend.app.models import (
    TestRun as RunModel,
    TestResult as ResultModel,
)

from backend.app.services.execution import (
    start_test_run,
    complete_test_run,
    fail_test_run,
    execute_test_run,
    save_test_result
)
@pytest.fixture
def pending_run(db_session, created_project):

    test_run = RunModel(
        project_id=created_project["id"]
    )

    db_session.add(test_run)
    db_session.commit()
    db_session.refresh(test_run)

    return test_run


def test_start_test_run(db_session, pending_run):

    result = start_test_run(db_session, pending_run)

    assert result.status == "running"
    assert result.started_at is not None
    assert result.completed_at is None


def test_complete_test_run(db_session, pending_run):

    start_test_run(db_session, pending_run)

    result = complete_test_run(db_session, pending_run)

    assert result.status == "completed"
    assert result.started_at is not None
    assert result.completed_at is not None
    assert result.completed_at >= result.started_at


def test_fail_test_run(db_session, pending_run):

    start_test_run(db_session, pending_run)

    result = fail_test_run(db_session, pending_run)

    assert result.status == "failed"
    assert result.started_at is not None
    assert result.completed_at is not None
    assert result.completed_at >= result.started_at

def test_complete_pending_run(db_session, pending_run):

    with pytest.raises(
        ValueError,
        match="Only running test runs can be completed"
    ):
        complete_test_run(db_session, pending_run)

    assert pending_run.status == "pending"


def test_fail_pending_run(db_session, pending_run):

    with pytest.raises(
        ValueError,
        match="Only running test runs can be failed"
    ):
        fail_test_run(db_session, pending_run)

    assert pending_run.status == "pending"


def test_start_running_run(db_session, pending_run):

    start_test_run(db_session, pending_run)

    with pytest.raises(
        ValueError,
        match="Only pending test runs can be started"
    ):
        start_test_run(db_session, pending_run)

    assert pending_run.status == "running"


def test_restart_completed_run(db_session, pending_run):

    start_test_run(db_session, pending_run)
    complete_test_run(db_session, pending_run)

    with pytest.raises(
        ValueError,
        match="Only pending test runs can be started"
    ):
        start_test_run(db_session, pending_run)

    assert pending_run.status == "completed"


def test_restart_failed_run(db_session, pending_run):

    start_test_run(db_session, pending_run)
    fail_test_run(db_session, pending_run)

    with pytest.raises(
        ValueError,
        match="Only pending test runs can be started"
    ):
        start_test_run(db_session, pending_run)

    assert pending_run.status == "failed"

def test_prevent_duplicate_execution(db_session, pending_run):

    run_id = pending_run.id

    with Session(bind=db_session.get_bind()) as second_session:

        second_run = second_session.get(RunModel, run_id)

        assert pending_run.status == "pending"
        assert second_run.status == "pending"

        start_test_run(db_session, pending_run)

        assert pending_run.status == "running"
        assert second_run.status == "pending"

        with pytest.raises(
            ValueError,
            match="Only pending test runs can be started"
        ):
            start_test_run(second_session, second_run)

        second_session.refresh(second_run)

        assert second_run.status == "running"
        assert second_run.started_at == pending_run.started_at


def test_prevent_overwriting_completed_run(
    db_session, pending_run
):

    start_test_run(db_session, pending_run)

    with Session(bind=db_session.get_bind()) as second_session:

        second_run = second_session.get(
            RunModel, pending_run.id
        )

        assert second_run.status == "running"

        complete_test_run(db_session, pending_run)

        assert second_run.status == "running"

        with pytest.raises(
            ValueError,
            match="Only running test runs can be failed"
        ):
            fail_test_run(second_session, second_run)

        second_session.refresh(second_run)

        assert second_run.status == "completed"
        assert second_run.completed_at == pending_run.completed_at


def test_prevent_overwriting_failed_run(
    db_session, pending_run
):

    start_test_run(db_session, pending_run)

    with Session(bind=db_session.get_bind()) as second_session:

        second_run = second_session.get(
            RunModel, pending_run.id
        )

        assert second_run.status == "running"

        fail_test_run(db_session, pending_run)

        assert second_run.status == "running"

        with pytest.raises(
            ValueError,
            match="Only running test runs can be completed"
        ):
            complete_test_run(second_session, second_run)

        second_session.refresh(second_run)

        assert second_run.status == "failed"
        assert second_run.completed_at == pending_run.completed_at


def test_execute_successful_run(db_session, pending_run):

    def successful_checks(db, test_run):
        assert test_run.status == "running"

    result = execute_test_run(
        db_session,
        pending_run,
        successful_checks
    )

    assert result.status == "completed"
    assert result.started_at is not None
    assert result.completed_at is not None


def test_execute_failed_run(db_session, pending_run):

    def failing_checks(db, test_run):
        assert test_run.status == "running"
        raise RuntimeError("Website check failed")

    with pytest.raises(
        RuntimeError,
        match="Website check failed"
    ):
        execute_test_run(
            db_session,
            pending_run,
            failing_checks
        )

    db_session.refresh(pending_run)

    assert pending_run.status == "failed"
    assert pending_run.started_at is not None
    assert pending_run.completed_at is not None


def test_execute_already_running_run(db_session, pending_run):

    start_test_run(db_session, pending_run)

    def unexpected_checks(db, test_run):
        pytest.fail("Checks should not execute")

    with pytest.raises(
        ValueError,
        match="Only pending test runs can be started"
    ):
        execute_test_run(
            db_session,
            pending_run,
            unexpected_checks
        )

    assert pending_run.status == "running"
    assert pending_run.completed_at is None


def test_save_execution_result(db_session, pending_run):

    def successful_checks(db, test_run):

        save_test_result(
            db,
            test_run,
            category="availability",
            check_name="http_status",
            status="passed",
            details={"status_code": 200}
        )

    result = execute_test_run(
        db_session,
        pending_run,
        successful_checks
    )

    assert result.status == "completed"
    assert len(result.results) == 1

    saved_result = result.results[0]

    assert saved_result.category == "availability"
    assert saved_result.check_name == "http_status"
    assert saved_result.status == "passed"
    assert saved_result.details == {"status_code": 200}


def test_rollback_execution_results(db_session, pending_run):

    def failing_checks(db, test_run):

        save_test_result(
            db,
            test_run,
            category="availability",
            check_name="http_status",
            status="passed",
            details={"status_code": 200}
        )

        db.flush()

        raise RuntimeError("Unexpected execution failure")

    with pytest.raises(
        RuntimeError,
        match="Unexpected execution failure"
    ):
        execute_test_run(
            db_session,
            pending_run,
            failing_checks
        )

    db_session.refresh(pending_run)

    assert pending_run.status == "failed"
    assert len(pending_run.results) == 0


def test_reject_result_for_pending_run(db_session, pending_run):

    with pytest.raises(
        ValueError,
        match="Results require a running test run"
    ):
        save_test_result(
            db_session,
            pending_run,
            category="availability",
            check_name="http_status",
            status="passed"
        )

    assert len(pending_run.results) == 0


def test_replace_previous_report(
    db_session, pending_run
):
    def successful_checks(db, test_run):
        save_test_result(
            db,
            test_run,
            category="availability",
            check_name="http_status",
            status="passed"
        )

    first_run = execute_test_run(
        db_session,
        pending_run,
        successful_checks
    )

    first_run_id = first_run.id
    first_result_id = first_run.results[0].id

    second_run = RunModel(
        project_id=first_run.project_id
    )

    db_session.add(second_run)
    db_session.commit()

    second_run = execute_test_run(
        db_session,
        second_run,
        successful_checks
    )

    db_session.expire_all()

    assert second_run.status == "completed"
    assert len(second_run.results) == 1

    assert db_session.get(
        RunModel, first_run_id
    ) is None

    assert db_session.get(
        ResultModel, first_result_id
    ) is None


def test_preserve_report_during_execution(
    db_session, pending_run
):
    start_test_run(db_session, pending_run)
    complete_test_run(db_session, pending_run)

    first_run_id = pending_run.id

    second_run = RunModel(
        project_id=pending_run.project_id
    )

    db_session.add(second_run)
    db_session.commit()

    start_test_run(db_session, second_run)

    assert second_run.status == "running"

    previous_run = db_session.get(
        RunModel, first_run_id
    )

    assert previous_run is not None
    assert previous_run.status == "completed"


def test_preserve_report_after_failed_execution(
    db_session, pending_run
):
    def successful_checks(db, test_run):
        save_test_result(
            db,
            test_run,
            category="availability",
            check_name="http_status",
            status="passed"
        )

    first_run = execute_test_run(
        db_session,
        pending_run,
        successful_checks
    )

    first_run_id = first_run.id
    first_result_id = first_run.results[0].id

    second_run = RunModel(
        project_id=first_run.project_id
    )

    db_session.add(second_run)
    db_session.commit()

    def failing_checks(db, test_run):
        raise RuntimeError("Execution failed")

    with pytest.raises(
        RuntimeError,
        match="Execution failed"
    ):
        execute_test_run(
            db_session,
            second_run,
            failing_checks
        )

    db_session.expire_all()

    assert second_run.status == "failed"

    previous_run = db_session.get(
        RunModel, first_run_id
    )

    assert previous_run is not None
    assert previous_run.status == "completed"

    assert db_session.get(
        ResultModel, first_result_id
    ) is not None


def test_report_retention_project_isolation(
    db_session, pending_run
):
    def successful_checks(db, test_run):
        save_test_result(
            db,
            test_run,
            category="availability",
            check_name="http_status",
            status="passed"
        )

    first_run = execute_test_run(
        db_session,
        pending_run,
        successful_checks
    )

    first_run_id = first_run.id
    project_id = first_run.project_id

    original_project = db_session.get(
        Project, project_id
    )

    other_project = Project(
        user_id=original_project.user_id,
        name="Second Project",
        website_url="https://example.com/"
    )

    db_session.add(other_project)
    db_session.flush()

    other_run = RunModel(
        project_id=other_project.id
    )

    db_session.add(other_run)
    db_session.commit()

    other_run = execute_test_run(
        db_session,
        other_run,
        successful_checks
    )

    other_run_id = other_run.id
    other_result_id = other_run.results[0].id

    new_run = RunModel(
        project_id=project_id
    )

    db_session.add(new_run)
    db_session.commit()

    new_run = execute_test_run(
        db_session,
        new_run,
        successful_checks
    )

    db_session.expire_all()

    assert new_run.status == "completed"

    assert db_session.get(
        RunModel, first_run_id
    ) is None

    assert db_session.get(
        RunModel, other_run_id
    ).status == "completed"

    assert db_session.get(
        ResultModel, other_result_id
    ) is not None
