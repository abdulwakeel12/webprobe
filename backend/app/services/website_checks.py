import httpx

from sqlalchemy.orm import Session

from backend.app.models import TestRun
from backend.app.services.execution import save_test_result

def check_http_status(url: str) -> dict:

    # Temporary restriction to a controlled test target
    if url not in ("https://example.com", "https://example.com/"):
        raise ValueError("Website is not an allowed test target")

    try:
        with httpx.Client(
            timeout=10.0,
            follow_redirects=False,
            trust_env=False
        ) as client:

            with client.stream("GET", url) as response:
                status_code = response.status_code

        if 200 <= status_code < 300:
            status = "passed"

        elif 300 <= status_code < 400:
            status = "warning"

        else:
            status = "failed"

        return {
            "category": "availability",
            "check_name": "http_status",
            "status": status,
            "details": {
                "status_code": status_code
            }
        }

    except httpx.RequestError as exc:

        return {
            "category": "availability",
            "check_name": "http_status",
            "status": "error",
            "details": {
                "error_type": type(exc).__name__
            }
        }


def run_website_checks(
    db: Session,
    test_run: TestRun
) -> None:

    url = test_run.project.website_url

    result = check_http_status(url)

    save_test_result(
        db,
        test_run,
        **result
    )
