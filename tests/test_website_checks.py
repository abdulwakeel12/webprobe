
import httpx
import pytest

from backend.app.services.website_checks import check_http_status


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
