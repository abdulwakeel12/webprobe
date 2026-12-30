
import time

import httpx
from sqlalchemy.orm import Session

from backend.app.models import TestRun
from backend.app.services.execution import save_test_result
from backend.app.services.secure_http import secure_get
from backend.app.services.browser_checks import (
    run_browser_checks,
    skipped_browser_checks,
)
from backend.app.services.tls_checks import run_tls_checks
from backend.app.services.check_results import result


TRUSTED_BROWSER_URLS = frozenset({
    "https://example.com",
    "https://example.com/",
    "https://www.python.org",
    "https://www.python.org/",
})


def check_http_status(url: str) -> dict:

    try:
        with httpx.Client(
            timeout=10.0,
            follow_redirects=False,
            trust_env=False,
        ) as client:

            start_time = time.perf_counter()

            with secure_get(client, url) as response:
                response_time_ms = round(
                    (time.perf_counter() - start_time) * 1000, 2
                )

                status_code = response.status_code
                redirect_location = response.headers.get("location")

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
                "status_code": status_code,
                "response_time_ms": response_time_ms,
                "redirect_location": redirect_location,
            },
        }

    except (httpx.RequestError, ValueError) as exc:

        return {
            "category": "availability",
            "check_name": "http_status",
            "status": "error",
            "details": {
                "error_type": type(exc).__name__,
            },
        }


def check_response_time(response_time_ms: float | None) -> dict:

    if response_time_ms is None:
        status = "skipped"

    elif response_time_ms <= 1000:
        status = "passed"

    elif response_time_ms <= 2000:
        status = "warning"

    else:
        status = "failed"

    return {
        "category": "performance",
        "check_name": "response_time",
        "status": status,
        "details": {
            "response_time_ms": response_time_ms,
        },
    }


def check_redirect(
    status_code: int | None,
    redirect_location: str | None,
) -> dict:

    if status_code is None:
        status = "skipped"

    elif status_code in (301, 302, 303, 307, 308):
        if redirect_location:
            status = "warning"
        else:
            status = "failed"

    elif 200 <= status_code < 300:
        status = "passed"

    else:
        status = "skipped"

    return {
        "category": "availability",
        "check_name": "redirect",
        "status": status,
        "details": {
            "status_code": status_code,
            "redirect_location": redirect_location,
        },
    }


def availability_checks(details):
    code = details.get("status_code")
    error = details.get("error_type", "")

    return [
        result(
            "availability",
            "connection_failure",
            "passed" if code is not None else
            "failed" if error == "ConnectError" else "skipped",
            error_type=error or None,
        ),
        result(
            "availability",
            "timeout",
            "failed" if error.endswith("Timeout") else
            "passed" if code is not None else "skipped",
            error_type=error or None,
        ),
    ]


def run_website_checks(db: Session, test_run: TestRun) -> None:

    url = test_run.project.website_url

    http_result = check_http_status(url)
    details = http_result["details"]

    # Redirect detection remains a diagnostic, not a 26th check.
    details["redirect"] = check_redirect(
        details.get("status_code"),
        details.get("redirect_location"),
    )

    results = [
        http_result,
        check_response_time(details.get("response_time_ms")),
    ]

    results.extend(availability_checks(details))

    code = details.get("status_code")

    if url not in TRUSTED_BROWSER_URLS:
        results.extend(
            skipped_browser_checks(
                "Browser testing is restricted to trusted demonstration URLs"
            )
        )

    elif code is not None and 200 <= code < 300:
        results.extend(run_browser_checks(url))

    else:
        results.extend(
            skipped_browser_checks(
                "HTTP response not successful"
            )
        )

    results.extend(run_tls_checks(url))

    if (
        len(results) != 25
        or len({
            (r["category"], r["check_name"])
            for r in results
        }) != 25
    ):
        raise RuntimeError("Expected 25 unique website checks")

    for item in results:
        save_test_result(db, test_run, **item)
