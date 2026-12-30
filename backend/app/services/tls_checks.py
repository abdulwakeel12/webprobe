
import socket
import ssl
import time
from urllib.parse import urljoin, urlsplit

import certifi
import httpx

from backend.app.services.check_results import result
from backend.app.services.url_security import resolve_public_ips
from backend.app.services.secure_http import secure_get


NAMES = (
    "https_availability",
    "certificate_expiry",
    "hostname_validity",
    "certificate_trust",
    "http_to_https_redirect",
)


def run_tls_checks(url):

    try:
        # Validate the submitted website.
        resolve_public_ips(url)

        parsed = urlsplit(url)
        hostname = parsed.hostname

        # Handle IPv6 hostnames correctly.
        host = f"[{hostname}]" if ":" in hostname else hostname

        https_url = f"https://{host}/"
        http_url = f"http://{host}/"

    except (ValueError, OSError) as exc:

        return [
            result(
                "ssl_https",
                name,
                "error",
                error_type=type(exc).__name__,
                reason="Website URL validation failed",
            )
            for name in NAMES
        ]

    values = {}

    try:
        public_ips = resolve_public_ips(https_url)

        context = ssl.create_default_context(
            cafile=certifi.where()
        )

        with socket.create_connection(
            (public_ips[0], 443), timeout=5
        ) as sock:

            with context.wrap_socket(
                sock, server_hostname=hostname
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

    except (OSError, ssl.SSLError, ValueError) as exc:

        values["https_availability"] = (
            "error",
            {"error_type": type(exc).__name__}
        )

    try:
        with httpx.Client(
            timeout=5,
            follow_redirects=False,
            trust_env=False,
        ) as client:

            with secure_get(client, http_url) as response:

                location = response.headers.get("location")

                target = urlsplit(
                    urljoin(http_url, location or "")
                )

                ok = (
                    response.status_code in (
                        301, 302, 303, 307, 308
                    )
                    and target.scheme == "https"
                    and target.hostname == hostname
                    and target.port in (None, 443)
                    and target.username is None
                    and target.password is None
                )

                values["http_to_https_redirect"] = (
                    "passed" if ok else "failed",
                    {
                        "status_code": response.status_code,
                        "location": location,
                    }
                )

    except (httpx.RequestError, ValueError) as exc:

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
                **details,
            )
        )

    return results
