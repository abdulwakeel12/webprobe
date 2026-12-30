
from contextlib import contextmanager

import httpx

from backend.app.services.url_security import resolve_public_ips


@contextmanager
def secure_get(client: httpx.Client, url: str):
    """Send a GET request to a validated public IP address."""

    original_url = httpx.URL(url)

    public_ips = resolve_public_ips(str(original_url))

    hostname = original_url.host

    pinned_url = original_url.copy_with(
        host=public_ips[0]
    )

    host_header = (
        f"[{hostname}]"
        if ":" in hostname
        else hostname
    )

    if original_url.port is not None:
        host_header = f"{host_header}:{original_url.port}"

    with client.stream(
        "GET",
        pinned_url,
        headers={
            "Host": host_header,
            "Connection": "close",
        },
        extensions={
            "sni_hostname": hostname,
        },
        follow_redirects=False,
    ) as response:
        yield response
