import pytest
import httpx
from backend.app.services.browser_checks import allowed, link_checks, classify_snapshot, skipped_browser_checks
from backend.app.services.website_checks import availability_checks

@pytest.mark.parametrize("url,expected", [("https://example.com/",True),("https://example.com.evil.org",False),("https://example.com@localhost",False),("http://example.com",False),("https://127.0.0.1",False)])
def test_allowed(url,expected):
    assert allowed(url) is expected

@pytest.mark.parametrize("details,expected", [({"status_code":200},["passed","passed"]),({"error_type":"ConnectError"},["failed","skipped"]),({"error_type":"ReadTimeout"},["skipped","failed"])])
def test_availability(details,expected):
    assert [r["status"] for r in availability_checks(details)] == expected

def test_links():
    def handler(request):
        assert request.url.host == "example.com"
        return httpx.Response(404)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        internal, external = link_checks(["https://example.com/bad","https://other.org/"],client)
    assert internal["status"] == "failed"
    assert external["status"] == "skipped"

def test_snapshot():
    data = dict(dom=100,load=9000,console_errors=["error"],uncaught_exceptions=[],failed_requests=[],http_4xx=["bad"],http_5xx=[],layouts=dict(desktop=0,tablet=0,mobile=10),resources=dict(images=["bad"],css=[],javascript=[],fonts=[]))
    results = {r["check_name"]:r["status"] for r in classify_snapshot(data)}
    assert len(results)==14
    assert results["page_loading"] == results["mobile"] == results["images"] == "failed"
    assert results["dom_loading"] == "passed"

def test_skipped():
    results = skipped_browser_checks("unavailable")
    assert len(results)==16
    assert all(r["status"]=="skipped" for r in results)
