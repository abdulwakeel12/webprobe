
import socket

import pytest

from backend.app.services.url_security import validate_public_url


@pytest.mark.parametrize("url", [
    "https://www.python.org",
    "http://www.python.org",
    "https://www.python.org:443",
    "http://www.python.org:80",
])
def test_public_url_allowed(monkeypatch, url):
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                6,
                "",
                ("93.184.216.34", 443),
            )
        ],
    )

    assert validate_public_url(url) == url


@pytest.mark.parametrize("url", [
    "http://localhost",
    "http://127.0.0.1",
    "http://10.0.0.1",
    "http://192.168.1.1",
    "http://172.16.0.1",
    "http://169.254.169.254",
    "http://0.0.0.0",
    "http://[::1]",
    "http://[fc00::1]",
    "http://224.0.0.1",
])
def test_non_public_url_blocked(url):
    with pytest.raises(ValueError):
        validate_public_url(url)


@pytest.mark.parametrize("url", [
    "ftp://example.com",
    "file:///etc/passwd",
    "https://",
    "https://user:password@example.com",
    "http://example.com:5432",
    "http://example.com:6379",
])
def test_invalid_url_blocked(url):
    with pytest.raises(ValueError):
        validate_public_url(url)


def test_dns_failure(monkeypatch):
    def fail(*args, **kwargs):
        raise socket.gaierror("DNS lookup failed")

    monkeypatch.setattr(socket, "getaddrinfo", fail)

    with pytest.raises(ValueError):
        validate_public_url("https://example.com")


def test_mixed_dns_addresses_blocked(monkeypatch):
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "",
             ("93.184.216.34", 443)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "",
             ("127.0.0.1", 443)),
        ],
    )

    with pytest.raises(ValueError):
        validate_public_url("https://example.com")
