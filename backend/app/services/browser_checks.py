
from urllib.parse import urlsplit, urldefrag

import httpx

from backend.app.services.check_results import result
from backend.app.services.url_security import resolve_public_ips
from backend.app.services.secure_http import secure_get


GROUPS = {
    "broken_links": ("internal_links", "external_links"),
    "performance": ("dom_loading", "page_loading"),
    "javascript_errors": ("console_errors", "uncaught_exceptions"),
    "network_requests": ("failed_requests", "http_4xx", "http_5xx"),
    "responsiveness": ("desktop", "tablet", "mobile"),
    "missing_resources": ("images", "css", "javascript", "fonts"),
}

MAX_REQUESTS = 50
MAX_LINKS = 10
MAX_RESPONSE_BYTES = 5 * 1024 * 1024


def allowed(url):
    try:
        resolve_public_ips(url)
        return True
    except ValueError:
        return False


def skipped_browser_checks(reason, status="skipped"):
    return [
        result(category, name, status, reason=reason)
        for category, names in GROUPS.items()
        for name in names
    ]


def link_checks(links, client, website_url):
    hostname = urlsplit(website_url).hostname

    internal = set()
    external = set()

    for url in links:
        try:
            parsed = urlsplit(url)

            if parsed.scheme not in ("http", "https"):
                continue

            if parsed.hostname == hostname:
                internal.add(urldefrag(url)[0])
            else:
                external.add(urldefrag(url)[0])

        except ValueError:
            continue

    internal = sorted(internal)

    broken = []
    unknown = []

    for url in internal[:MAX_LINKS]:
        try:
            with secure_get(client, url) as response:
                if response.status_code >= 400:
                    broken.append(url)
                elif not 200 <= response.status_code < 300:
                    unknown.append(url)

        except (httpx.RequestError, ValueError):
            unknown.append(url)

    status = (
        "failed" if broken else
        "warning" if unknown or len(internal) > MAX_LINKS else
        "passed" if internal else
        "skipped"
    )

    return [
        result(
            "broken_links",
            "internal_links",
            status,
            checked=min(len(internal), MAX_LINKS),
            broken=broken,
            unverified=unknown,
            total=len(internal),
        ),
        result(
            "broken_links",
            "external_links",
            "skipped",
            count=len(external),
            reason="External link testing is outside the current scope",
        ),
    ]


def classify_snapshot(data):
    out = []

    for name, key, limit in [
        ("dom_loading", "dom", 2000),
        ("page_loading", "load", 4000),
    ]:
        ms = data[key]

        status = (
            "skipped" if not ms else
            "passed" if ms <= limit else
            "warning" if ms <= limit * 2 else
            "failed"
        )

        out.append(
            result(
                "performance",
                name,
                status,
                milliseconds=ms,
            )
        )

    for name in (
        "console_errors",
        "uncaught_exceptions",
        "failed_requests",
        "http_4xx",
        "http_5xx",
    ):
        items = data[name]

        category = (
            "javascript_errors"
            if name in ("console_errors", "uncaught_exceptions")
            else "network_requests"
        )

        out.append(
            result(
                category,
                name,
                "failed" if items else "passed",
                count=len(items),
                examples=items[:10],
            )
        )

    for name, overflow in data["layouts"].items():
        out.append(
            result(
                "responsiveness",
                name,
                "failed" if overflow > 1 else "passed",
                overflow_px=overflow,
            )
        )

    for name, items in data["resources"].items():
        out.append(
            result(
                "missing_resources",
                name,
                "failed" if items else "passed",
                count=len(items),
                examples=items[:10],
            )
        )

    return out


def run_browser_checks(url):

    if not allowed(url):
        return skipped_browser_checks(
            "Website URL is not allowed",
            "error",
        )

    from playwright.sync_api import sync_playwright, Error

    data = {
        key: []
        for key in (
            "console_errors",
            "uncaught_exceptions",
            "failed_requests",
            "http_4xx",
            "http_5xx",
        )
    }

    data["resources"] = {
        key: []
        for key in (
            "images",
            "css",
            "javascript",
            "fonts",
        )
    }

    kinds = {
        "image": "images",
        "stylesheet": "css",
        "script": "javascript",
        "font": "fonts",
    }

    blocked = set()
    count = 0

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
            key = (
                "http_5xx"
                if response.status >= 500
                else "http_4xx"
            )

            data[key].append(response.url)
            missing(response.request)

    try:
        with httpx.Client(
            timeout=5,
            follow_redirects=False,
            trust_env=False,
            limits=httpx.Limits(
                max_keepalive_connections=0,
            ),
        ) as client:

            def route_request(route):
                nonlocal count

                count += 1
                request = route.request

                if (
                    count > MAX_REQUESTS
                    or request.method != "GET"
                ):
                    blocked.add(request.url)
                    route.abort()
                    return

                try:
                    with secure_get(
                        client, request.url
                    ) as response:

                        if 300 <= response.status_code < 400:
                            blocked.add(request.url)
                            route.abort()
                            return

                        body = bytearray()

                        for chunk in response.iter_bytes():
                            if (
                                len(body) + len(chunk)
                                > MAX_RESPONSE_BYTES
                            ):
                                blocked.add(request.url)
                                route.abort()
                                return

                            body.extend(chunk)

                        headers = {
                            key: value
                            for key, value in response.headers.items()
                            if key.lower() not in (
                                "content-encoding",
                                "content-length",
                                "transfer-encoding",
                                "connection",
                                "set-cookie",
                            )
                        }

                        route.fulfill(
                            status=response.status_code,
                            headers=headers,
                            body=bytes(body),
                        )

                except ValueError:
                    blocked.add(request.url)
                    route.abort()

                except (httpx.HTTPError, Error):
                    route.abort()

            with sync_playwright() as p:

                browser = p.chromium.launch(
                    headless=True,
                    args=[
                        "--force-webrtc-ip-handling-policy=disable_non_proxied_udp",
                        "--disable-quic",
                    ],
                )

                try:
                    context = browser.new_context(
                        service_workers="block",
                        accept_downloads=False,
                        viewport={
                            "width": 1280,
                            "height": 800,
                        },
                    )

                    context.route("**/*", route_request)

                    context.route_web_socket(
                        "**/*",
                        lambda ws: ws.close(),
                    )

                    page = context.new_page()

                    page.on(
                        "console",
                        lambda msg:
                        data["console_errors"].append(
                            msg.text[:500]
                        )
                        if msg.type == "error" else None,
                    )

                    page.on(
                        "pageerror",
                        lambda exc:
                        data["uncaught_exceptions"].append(
                            str(exc)[:500]
                        ),
                    )

                    page.on("requestfailed", failed)
                    page.on("response", response_event)

                    nav = page.goto(
                        url,
                        wait_until="load",
                        timeout=60000,
                    )

                    if nav is None or not nav.ok:
                        return skipped_browser_checks(
                            "Browser navigation unsuccessful",
                            "error",
                        )

                    timing = page.evaluate("""
                        () => {
                            const n = performance
                                .getEntriesByType('navigation')[0];

                            return {
                                dom: n.domContentLoadedEventEnd,
                                load: n.loadEventEnd
                            };
                        }
                    """)

                    data.update(timing)

                    links = page.locator(
                        "a[href]"
                    ).evaluate_all(
                        "els => els.map(e => e.href)"
                    )

                    data["layouts"] = {}

                    for name, width in (
                        ("desktop", 1280),
                        ("tablet", 768),
                        ("mobile", 375),
                    ):
                        page.set_viewport_size({
                            "width": width,
                            "height": 800,
                        })

                        data["layouts"][name] = page.evaluate(
                            "Math.max(0, "
                            "document.documentElement.scrollWidth "
                            "- innerWidth)"
                        )

                    data["resources"]["images"].extend(
                        page.locator("img").evaluate_all("""
                            els => els.filter(
                                e => e.complete
                                && !e.naturalWidth
                                && e.currentSrc
                            ).map(e => e.currentSrc)
                        """)
                    )

                    out = classify_snapshot(data)

                    if blocked:
                        for item in out:
                            if item["status"] == "passed":
                                item["status"] = "warning"

                                item["details"]["coverage_note"] = (
                                    "Some browser requests were blocked"
                                )

                    out.extend(
                        link_checks(links, client, url)
                    )

                    return out

                finally:
                    browser.close()

    except Error as exc:
        print(f"Playwright error: {exc}")
        return skipped_browser_checks(
        type(exc).__name__,
        "error",
    )
