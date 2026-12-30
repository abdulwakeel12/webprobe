import pytest
import httpx

from backend.app.services import browser_checks, secure_http
from backend.app.services.browser_checks import (
    allowed,
    link_checks,
    classify_snapshot,
    skipped_browser_checks,
)
from backend.app.services.website_checks import availability_checks


@pytest.fixture(autouse=True)
def mock_dns(monkeypatch):

    def mock_resolve_public_ips(url):
        from urllib.parse import urlsplit

        parsed = urlsplit(url)

        if parsed.scheme not in ("http", "https"):
            raise ValueError("Unsupported scheme")

        if parsed.username is not None or parsed.password is not None:
            raise ValueError("URL credentials are not allowed")

        if parsed.hostname in (
            "example.com",
            "www.python.org",
            "example.com.evil.org",
        ):
            return ["93.184.216.34"]

        raise ValueError("Non-public or unknown destination")

    monkeypatch.setattr(
        browser_checks,
        "resolve_public_ips",
        mock_resolve_public_ips,
    )

    monkeypatch.setattr(
        secure_http,
        "resolve_public_ips",
        mock_resolve_public_ips,
    )


@pytest.mark.parametrize(
    "url, expected",
    [
        ("https://example.com/", True),
        ("https://www.python.org/", True),
        ("https://example.com.evil.org", True),
        ("http://example.com", True),
        ("https://example.com@localhost", False),
        ("https://127.0.0.1", False),
        ("http://localhost", False),
        ("http://192.168.1.1", False),
        ("http://10.0.0.1", False),
        ("ftp://example.com", False),
        ("file:///etc/passwd", False),
    ],
)
def test_allowed(url, expected):
    assert allowed(url) is expected


@pytest.mark.parametrize(
    "details, expected",
    [
        (
            {"status_code": 200},
            ["passed", "passed"],
        ),
        (
            {"error_type": "ConnectError"},
            ["failed", "skipped"],
        ),
        (
            {"error_type": "ReadTimeout"},
            ["skipped", "failed"],
        ),
    ],
)
def test_availability(details, expected):
    assert [
        r["status"]
        for r in availability_checks(details)
    ] == expected


def test_links():

    def handler(request):
        assert request.url.host == "93.184.216.34"
        assert request.headers["Host"] == "example.com"
        assert request.extensions["sni_hostname"] == "example.com"

        return httpx.Response(404)

    with httpx.Client(
        transport=httpx.MockTransport(handler)
    ) as client:

        internal, external = link_checks(
            [
                "https://example.com/bad",
                "https://other.org/",
            ],
            client,
            "https://example.com",
        )

    assert internal["status"] == "failed"
    assert internal["details"]["checked"] == 1
    assert internal["details"]["broken"] == [
        "https://example.com/bad"
    ]

    assert external["status"] == "skipped"
    assert external["details"]["count"] == 1


def test_snapshot():

    data = {
        "dom": 100,
        "load": 9000,
        "console_errors": ["error"],
        "uncaught_exceptions": [],
        "failed_requests": [],
        "http_4xx": ["bad"],
        "http_5xx": [],
        "layouts": {
            "desktop": 0,
            "tablet": 0,
            "mobile": 10,
        },
        "resources": {
            "images": ["bad"],
            "css": [],
            "javascript": [],
            "fonts": [],
        },
    }

    results = {
        r["check_name"]: r["status"]
        for r in classify_snapshot(data)
    }

    assert len(results) == 14

    assert (
        results["page_loading"]
        == results["mobile"]
        == results["images"]
        == "failed"
    )

    assert results["dom_loading"] == "passed"


def test_skipped():

    results = skipped_browser_checks("unavailable")

    assert len(results) == 16

    assert all(
        r["status"] == "skipped"
        for r in results
    )


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1",
        "http://192.168.1.1",
        "http://10.0.0.1",
        "http://169.254.169.254",
    ],
)
def test_tls_rejects_private_targets(monkeypatch, url):
    from backend.app.services import tls_checks

    def unexpected_connection(*args, **kwargs):
        pytest.fail("Private network connection must be blocked")

    monkeypatch.setattr(
        tls_checks.socket,
        "create_connection",
        unexpected_connection,
    )

    results = tls_checks.run_tls_checks(url)

    assert len(results) == 5

    assert all(
        item["status"] == "error"
        for item in results
    )

    assert all(
        item["category"] == "ssl_https"
        for item in results
    )

    assert {
        item["check_name"] for item in results
    } == set(tls_checks.NAMES)
