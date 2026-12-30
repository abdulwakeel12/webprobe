
import ipaddress
import socket
from urllib.parse import urlsplit


def resolve_public_ips(url: str) -> list[str]:
    """Validate a URL and return its resolved public IP addresses."""

    parsed = urlsplit(url)

    if parsed.scheme not in ("http", "https"):
        raise ValueError("Only HTTP and HTTPS URLs are allowed.")

    if not parsed.hostname:
        raise ValueError("Invalid website hostname.")

    if parsed.username is not None or parsed.password is not None:
        raise ValueError("URL credentials are not allowed.")

    port = parsed.port

    if port is not None and port not in (80, 443):
        raise ValueError("Only standard web ports are allowed.")

    hostname = parsed.hostname

    try:
        addresses = socket.getaddrinfo(
            hostname,
            port or (443 if parsed.scheme == "https" else 80),
            type=socket.SOCK_STREAM,
        )
    except OSError as exc:
        raise ValueError("Unable to resolve website hostname.") from exc

    if not addresses:
        raise ValueError("No IP addresses found.")

    public_ips = []

    for address in addresses:
        ip = ipaddress.ip_address(address[4][0])

        if isinstance(ip, ipaddress.IPv6Address):
            ip = ip.ipv4_mapped or ip

        if not ip.is_global or ip.is_multicast:
            raise ValueError("Non-public IP addresses are not allowed.")

        public_ips.append(str(ip))

    return list(dict.fromkeys(public_ips))


def validate_public_url(url: str) -> str:
    """Validate a public website URL and return the original URL."""

    resolve_public_ips(url)
    return url
