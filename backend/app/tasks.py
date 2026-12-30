
from backend.app.celery_app import celery_app
from backend.app.database import SessionLocal
from backend.app.models import TestRun
from backend.app.services.execution import (
    execute_test_run,
    RunClaimError,
)
from backend.app.services.website_checks import run_website_checks
from backend.app.services.url_security import validate_public_url


def run_allowed_website_checks(db, test_run):

    validate_public_url(test_run.project.website_url)

    run_website_checks(db, test_run)


@celery_app.task
def execute_website_test(run_id: int) -> None:

    with SessionLocal() as db:

        test_run = db.get(TestRun, run_id)

        if test_run is None or test_run.status != "queued":
            return

        try:
            execute_test_run(
                db,
                test_run,
                run_allowed_website_checks,
                expected_status="queued",
            )

        except RunClaimError:
            return
