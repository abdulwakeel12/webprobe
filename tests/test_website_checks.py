
from types import SimpleNamespace

import httpx
import pytest

from backend.app.services import secure_http
from backend.app.services import website_checks
from backend.app.services.website_checks import (
    check_http_status,
    check_redirect,
    check_response_time,
)


@pytest.fixture(autouse=True)
def mock_public_dns(monkeypatch):
    monkeypatch.setattr(
        secure_http,
        "resolve_public_ips",
        lambda url: ["93.184.216.34"],
    )


@pytest.mark.parametrize(
    "status_code, expected_status",
    [
        (200, "passed"),
        (204, "passed"),
        (301, "warning"),
        (302, "warning"),
        (404, "failed"),
        (500, "failed"),
    ],
)
def test_http_status_classification(
    monkeypatch, status_code, expected_status
):
    def handler(request):
        return httpx.Response(status_code)

    transport = httpx.MockTransport(handler)
    original_client = httpx.Client

    def mock_client(*args, **kwargs):
        return original_client(
            *args,
            transport=transport,
            **kwargs,
        )

    monkeypatch.setattr(httpx, "Client", mock_client)

    result = check_http_status("https://example.com")

    assert result["category"] == "availability"
    assert result["check_name"] == "http_status"
    assert result["status"] == expected_status
    assert result["details"]["status_code"] == status_code


@pytest.mark.parametrize(
    "exception_type",
    [
        httpx.ConnectError,
        httpx.ReadTimeout,
        httpx.ConnectTimeout,
    ],
)
def test_http_network_error(monkeypatch, exception_type):
    def handler(request):
        raise exception_type(
            "Simulated network error",
            request=request,
        )

    transport = httpx.MockTransport(handler)
    original_client = httpx.Client

    def mock_client(*args, **kwargs):
        return original_client(
            *args,
            transport=transport,
            **kwargs,
        )

    monkeypatch.setattr(httpx, "Client", mock_client)

    result = check_http_status("https://example.com")

    assert result["category"] == "availability"
    assert result["check_name"] == "http_status"
    assert result["status"] == "error"
    assert result["details"]["error_type"] == exception_type.__name__


@pytest.mark.parametrize(
    "url, hostname",
    [
        ("https://google.com", "google.com"),
        ("https://github.com", "github.com"),
        ("https://www.python.org", "www.python.org"),
    ],
)
def test_public_website_target(monkeypatch, url, hostname):
    def handler(request):
        assert request.url.host == "93.184.216.34"
        assert request.headers["Host"] == hostname
        assert request.extensions["sni_hostname"] == hostname

        return httpx.Response(200)

    transport = httpx.MockTransport(handler)
    original_client = httpx.Client

    def mock_client(*args, **kwargs):
        return original_client(
            *args,
            transport=transport,
            **kwargs,
        )

    monkeypatch.setattr(httpx, "Client", mock_client)

    result = check_http_status(url)

    assert result["status"] == "passed"
    assert result["details"]["status_code"] == 200


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1",
        "http://192.168.1.1",
        "http://10.0.0.1",
        "http://169.254.169.254",
    ],
)
def test_private_website_target(monkeypatch, url):
    from backend.app.services.url_security import resolve_public_ips

    monkeypatch.setattr(
        secure_http,
        "resolve_public_ips",
        resolve_public_ips,
    )

    def handler(request):
        pytest.fail("Private network request must be blocked")

    transport = httpx.MockTransport(handler)
    original_client = httpx.Client

    def mock_client(*args, **kwargs):
        return original_client(
            *args,
            transport=transport,
            **kwargs,
        )

    monkeypatch.setattr(httpx, "Client", mock_client)

    result = check_http_status(url)

    assert result["status"] == "error"
    assert result["details"]["error_type"] == "ValueError"


@pytest.mark.parametrize(
    "response_time_ms, expected_status",
    [
        (231.47, "passed"),
        (1000, "passed"),
        (1000.01, "warning"),
        (1500, "warning"),
        (2000, "warning"),
        (2000.01, "failed"),
        (3000, "failed"),
        (None, "skipped"),
    ],
)
def test_check_response_time(
    response_time_ms, expected_status
):
    result = check_response_time(response_time_ms)

    assert result["category"] == "performance"
    assert result["check_name"] == "response_time"
    assert result["status"] == expected_status
    assert result["details"] == {
        "response_time_ms": response_time_ms,
    }


@pytest.mark.parametrize(
    "status_code, redirect_location, expected_status",
    [
        (200, None, "passed"),
        (204, None, "passed"),
        (301, "/new", "warning"),
        (302, None, "failed"),
        (303, "/new", "warning"),
        (307, "/new", "warning"),
        (308, "/new", "warning"),
        (304, None, "skipped"),
        (500, None, "skipped"),
        (None, None, "skipped"),
    ],
)
def test_check_redirect(
    status_code, redirect_location, expected_status
):
    result = check_redirect(status_code, redirect_location)

    assert result["category"] == "availability"
    assert result["check_name"] == "redirect"
    assert result["status"] == expected_status
    assert result["details"] == {
        "status_code": status_code,
        "redirect_location": redirect_location,
    }


def test_http_redirect_location(monkeypatch):
    def handler(request):
        assert request.url.host == "93.184.216.34"
        assert request.headers["Host"] == "example.com"
        assert request.extensions["sni_hostname"] == "example.com"
        assert request.url.path == "/"

        return httpx.Response(
            301,
            headers={"Location": "/new"},
        )

    transport = httpx.MockTransport(handler)
    original_client = httpx.Client

    def mock_client(*args, **kwargs):
        return original_client(
            *args,
            transport=transport,
            **kwargs,
        )

    monkeypatch.setattr(httpx, "Client", mock_client)

    result = check_http_status("https://example.com")

    assert result["details"]["status_code"] == 301
    assert result["details"]["redirect_location"] == "/new"


@pytest.mark.parametrize(
    "url, status_code, expected_browser_execution",
    [
        ("https://example.com", 200, True),
        ("https://example.com/", 200, True),
        ("https://www.python.org", 200, True),
        ("https://www.python.org/", 200, True),
        ("https://github.com", 200, False),
        ("https://google.com", 200, False),
        ("https://example.com.evil.org", 200, False),
        ("https://example.com/other", 200, False),
        ("https://example.com", 404, False),
    ],
)
def test_browser_execution_policy(
    monkeypatch,
    url,
    status_code,
    expected_browser_execution,
):
    browser_calls = []
    saved_results = []

    test_run = SimpleNamespace(
        project=SimpleNamespace(website_url=url)
    )

    monkeypatch.setattr(
        website_checks,
        "check_http_status",
        lambda url: {
            "category": "availability",
            "check_name": "http_status",
            "status": "passed" if status_code == 200 else "failed",
            "details": {
                "status_code": status_code,
                "response_time_ms": 100,
                "redirect_location": None,
            },
        },
    )

    def mock_browser(target_url):
        browser_calls.append(target_url)

        return [
            {**item, "status": "passed"}
            for item in website_checks.skipped_browser_checks(
                "Simulated browser results"
            )
        ]

    monkeypatch.setattr(
        website_checks,
        "run_browser_checks",
        mock_browser,
    )

    monkeypatch.setattr(
        website_checks,
        "run_tls_checks",
        lambda url: [
            {
                "category": "ssl_https",
                "check_name": name,
                "status": "passed",
                "details": {},
            }
            for name in (
                "https_availability",
                "certificate_expiry",
                "hostname_validity",
                "certificate_trust",
                "http_to_https_redirect",
            )
        ],
    )

    monkeypatch.setattr(
        website_checks,
        "save_test_result",
        lambda db, test_run, **item: saved_results.append(item),
    )

    website_checks.run_website_checks(None, test_run)

    assert len(saved_results) == 25

    assert len({
        (item["category"], item["check_name"])
        for item in saved_results
    }) == 25

    assert browser_calls == (
        [url] if expected_browser_execution else []
    )

    browser_results = saved_results[4:20]

    assert len(browser_results) == 16

    expected_status = (
        "passed" if expected_browser_execution else "skipped"
    )

    assert all(
        item["status"] == expected_status
        for item in browser_results
    )
