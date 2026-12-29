
import socket
import ssl
import time
from urllib.parse import urljoin, urlsplit

import certifi
import httpx

from backend.app.services.check_results import result


NAMES = (
    "https_availability",
    "certificate_expiry",
    "hostname_validity",
    "certificate_trust",
    "http_to_https_redirect",
)


def run_tls_checks(url):
    if url not in ("https://example.com", "https://example.com/"):
        raise ValueError("Website is not an allowed test target")

    values = {}

    try:
        context = ssl.create_default_context(
            cafile=certifi.where()
        )

        with socket.create_connection(
            ("example.com", 443), timeout=5
        ) as sock:

            with context.wrap_socket(
                sock, server_hostname="example.com"
            ) as tls:

                certificate = tls.getpeercert()

                days = (
                    ssl.cert_time_to_seconds(
                        certificate["notAfter"]
                    ) - time.time()
                ) / 86400

                values["https_availability"] = (
                    "passed", {}
                )

                values["hostname_validity"] = (
                    "passed", {}
                )

                values["certificate_trust"] = (
                    "passed", {}
                )

                values["certificate_expiry"] = (
                    "warning" if days < 30 else "passed",
                    {"days_remaining": round(days, 2)}
                )

    except ssl.SSLCertVerificationError as exc:
        values["https_availability"] = (
            "failed",
            {"reason": "Certificate verification failed"}
        )

        if exc.verify_code == 62:
            name = "hostname_validity"
        elif exc.verify_code == 10:
            name = "certificate_expiry"
        else:
            name = "certificate_trust"

        values[name] = (
            "failed",
            {"verify_code": exc.verify_code}
        )

    except (OSError, ssl.SSLError) as exc:
        values["https_availability"] = (
            "error",
            {"error_type": type(exc).__name__}
        )

    try:
        with httpx.Client(
            timeout=5,
            follow_redirects=False,
            trust_env=False
        ) as client:

            with client.stream(
                "GET", "http://example.com/"
            ) as response:

                location = response.headers.get("location")

                target = urlsplit(
                    urljoin(
                        "http://example.com/",
                        location or ""
                    )
                )

                ok = (
                    response.status_code in (
                        301, 302, 303, 307, 308
                    )
                    and target.scheme == "https"
                    and target.hostname == "example.com"
                )

                values["http_to_https_redirect"] = (
                    "passed" if ok else "failed",
                    {
                        "status_code": response.status_code,
                        "location": location
                    }
                )

    except httpx.RequestError as exc:
        values["http_to_https_redirect"] = (
            "error",
            {"error_type": type(exc).__name__}
        )

    results = []

    for name in NAMES:
        status, details = values.get(
            name, ("skipped", {})
        )

        results.append(
            result(
                "ssl_https",
                name,
                status,
                **details
            )
        )

    return results
