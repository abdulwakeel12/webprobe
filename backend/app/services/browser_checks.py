from urllib.parse import urlsplit, urldefrag
import httpx
from backend.app.services.check_results import result

GROUPS = {
    "broken_links": ("internal_links", "external_links"),
    "performance": ("dom_loading", "page_loading"),
    "javascript_errors": ("console_errors", "uncaught_exceptions"),
    "network_requests": ("failed_requests", "http_4xx", "http_5xx"),
    "responsiveness": ("desktop", "tablet", "mobile"),
    "missing_resources": ("images", "css", "javascript", "fonts"),
}


def allowed(url):
    try:
        p = urlsplit(url)
        return p.scheme == "https" and p.netloc.lower() in ("example.com", "example.com:443")
    except ValueError:
        return False


def skipped_browser_checks(reason, status="skipped"):
    return [result(c, n, status, reason=reason) for c, names in GROUPS.items() for n in names]


def link_checks(links, client):
    internal = sorted({urldefrag(u)[0] for u in links if allowed(u)})
    external = sorted({u for u in links if not allowed(u) and u.startswith(("http://", "https://"))})
    broken, unknown = [], []
    for url in internal[:10]:
        try:
            with client.stream("GET", url) as response:
                if response.status_code >= 400:
                    broken.append(url)
                elif not 200 <= response.status_code < 300:
                    unknown.append(url)
        except httpx.RequestError:
            unknown.append(url)
    status = "failed" if broken else "warning" if unknown or len(internal)>10 else "passed" if internal else "skipped"
    return [result("broken_links", "internal_links", status, checked=min(len(internal),10), broken=broken, unverified=unknown, total=len(internal)),
            result("broken_links", "external_links", "skipped", count=len(external), reason="External destinations blocked by controlled-target policy")]


def classify_snapshot(data):
    out = []
    for name, key, limit in [("dom_loading", "dom", 2000), ("page_loading", "load", 4000)]:
        ms = data[key]
        out.append(result("performance", name, "skipped" if not ms else "passed" if ms <= limit else "warning" if ms <= limit*2 else "failed", milliseconds=ms))
    for name in ("console_errors", "uncaught_exceptions", "failed_requests", "http_4xx", "http_5xx"):
        items = data[name]
        category = "javascript_errors" if name in ("console_errors", "uncaught_exceptions") else "network_requests"
        out.append(result(category, name, "failed" if items else "passed", count=len(items), examples=items[:10]))
    for name, overflow in data["layouts"].items():
        out.append(result("responsiveness", name, "failed" if overflow > 1 else "passed", overflow_px=overflow))
    for name, items in data["resources"].items():
        out.append(result("missing_resources", name, "failed" if items else "passed", count=len(items), examples=items[:10]))
    return out


def run_browser_checks(url):
    if url not in ("https://example.com", "https://example.com/"):
        raise ValueError("Website is not an allowed test target")
    from playwright.sync_api import sync_playwright, Error
    data = {k: [] for k in ("console_errors", "uncaught_exceptions", "failed_requests", "http_4xx", "http_5xx")}
    data["resources"] = {k: [] for k in ("images", "css", "javascript", "fonts")}
    kinds = {"image":"images", "stylesheet":"css", "script":"javascript", "font":"fonts"}
    blocked = set()
    def missing(request):
        kind = kinds.get(request.resource_type)
        if kind:
            data["resources"][kind].append(request.url)
    def failed(request):
        if request.url not in blocked:
            data["failed_requests"].append(request.url)
            missing(request)
    def response_event(response):
        if response.status >= 400:
            data["http_5xx" if response.status >= 500 else "http_4xx"].append(response.url)
            missing(response.request)
    count = 0
    def route_request(route):
        nonlocal count
        count += 1
        if not allowed(route.request.url) or count > 50 or route.request.method != "GET":
            blocked.add(route.request.url)
            route.abort()
            return
        try:
            response = route.fetch(max_redirects=0, timeout=5000)
            if 300 <= response.status < 400:
                blocked.add(route.request.url)
                route.abort()
            else:
                route.fulfill(response=response)
        except Error:
            route.abort()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                context = browser.new_context(service_workers="block", accept_downloads=False, viewport={"width":1280,"height":800})
                context.route("**/*", route_request)
                context.route_web_socket("**/*", lambda ws: ws.close())
                page = context.new_page()
                page.on("console", lambda msg: data["console_errors"].append(msg.text[:500]) if msg.type == "error" else None)
                page.on("pageerror", lambda exc: data["uncaught_exceptions"].append(str(exc)[:500]))
                page.on("requestfailed", failed)
                page.on("response", response_event)
                nav = page.goto(url, wait_until="load", timeout=15000)
                if nav is None or not nav.ok:
                    return skipped_browser_checks("Browser navigation unsuccessful", "error")
                timing = page.evaluate("""() => {const n=performance.getEntriesByType('navigation')[0]; return {dom:n.domContentLoadedEventEnd,load:n.loadEventEnd}}""")
                data.update(timing)
                links = page.locator("a[href]").evaluate_all("els => els.map(e => e.href)")
                data["layouts"] = {}
                for name, width in (("desktop",1280),("tablet",768),("mobile",375)):
                    page.set_viewport_size({"width":width,"height":800})
                    data["layouts"][name] = page.evaluate("Math.max(0, document.documentElement.scrollWidth - innerWidth)")
                data["resources"]["images"].extend(page.locator("img").evaluate_all("els => els.filter(e => e.complete && !e.naturalWidth && e.currentSrc).map(e => e.currentSrc)"))
                out = classify_snapshot(data)
                if blocked:
                    for item in out:
                        if item["status"] == "passed":
                            item["status"] = "warning"
                            item["details"]["coverage_note"] = "Some browser requests were blocked"
                with httpx.Client(timeout=5, follow_redirects=False, trust_env=False) as client:
                    out.extend(link_checks(links, client))
                return out
            finally:
                browser.close()
    except Error as exc:
        return skipped_browser_checks(type(exc).__name__, "error")
