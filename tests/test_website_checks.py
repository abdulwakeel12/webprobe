import httpx
import pytest

from backend.app.services.website_checks import check_http_status, check_redirect


@pytest.mark.parametrize(
    "status_code, expected_status",
    [
        (200, "passed"),
        (204, "passed"),
        (301, "warning"),
        (302, "warning"),
        (404, "failed"),
        (500, "failed"),
    ]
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
            **kwargs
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
    ]
)
def test_http_network_error(monkeypatch, exception_type):
    def handler(request):
        raise exception_type(
            "Simulated network error",
            request=request
        )

    transport = httpx.MockTransport(handler)
    original_client = httpx.Client

    def mock_client(*args, **kwargs):
        return original_client(
            *args,
            transport=transport,
            **kwargs
        )

    monkeypatch.setattr(httpx, "Client", mock_client)

    result = check_http_status("https://example.com")

    assert result["category"] == "availability"
    assert result["check_name"] == "http_status"
    assert result["status"] == "error"
    assert result["details"]["error_type"] == exception_type.__name__


def test_unsupported_website_target(monkeypatch):
    def unexpected_client(*args, **kwargs):
        pytest.fail("HTTP client should not be created")

    monkeypatch.setattr(httpx, "Client", unexpected_client)

    with pytest.raises(
        ValueError,
        match="Website is not an allowed test target"
    ):
        check_http_status("https://google.com")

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
    ]
)
def test_check_response_time(
    response_time_ms, expected_status
):
    from backend.app.services.website_checks import (
        check_response_time
    )

    result = check_response_time(response_time_ms)

    assert result["category"] == "performance"
    assert result["check_name"] == "response_time"
    assert result["status"] == expected_status
    assert result["details"] == {
        "response_time_ms": response_time_ms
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
    ]
)
def test_check_redirect(status_code, redirect_location, expected_status):
    result = check_redirect(status_code, redirect_location)
    assert result["category"] == "availability"
    assert result["check_name"] == "redirect"
    assert result["status"] == expected_status
    assert result["details"] == {
        "status_code": status_code,
        "redirect_location": redirect_location
    }


def test_http_redirect_location(monkeypatch):
    def handler(request):
        assert request.url.host == "example.com"
        assert request.url.path == "/"
        return httpx.Response(301, headers={"Location": "/new"})

    transport = httpx.MockTransport(handler)
    original_client = httpx.Client

    def mock_client(*args, **kwargs):
        return original_client(*args, transport=transport, **kwargs)

    monkeypatch.setattr(httpx, "Client", mock_client)
    result = check_http_status("https://example.com")
    assert result["details"]["status_code"] == 301
    assert result["details"]["redirect_location"] == "/new"
