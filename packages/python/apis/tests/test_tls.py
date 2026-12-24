# Copyright 2023-2026 Pietro Bondioli
"""The HTTPS path: a certificate made in the test, trusted or not, and the TLS 1.2 floor."""

import contextlib
import socket
import ssl
import threading
from collections.abc import Iterator
from pathlib import Path
from typing import Final

import pytest

from brasil_interface_apis import http
from brasil_interface_apis.errors import ApiErrorKind, BrasilInterfaceApiError
from brasil_interface_apis.http import client_of, get, get_json

TLS_DIR: Final = Path(__file__).resolve().parents[1] / "build" / "tls"
ANSWER: Final = b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\n[]"


@pytest.fixture
def no_waits(monkeypatch: pytest.MonkeyPatch) -> None:
    """Skip the retry waits."""

    def skip(_seconds: float) -> None:
        """Return at once, instead of waiting."""

    monkeypatch.setattr(http.time, "sleep", skip)


@pytest.fixture
def local_cert() -> tuple[Path, Path]:
    """Return the certificate and key of 127.0.0.1 that `make tls-cert` made (apis/build/tls)."""
    cert, key = TLS_DIR / "cert.pem", TLS_DIR / "key.pem"
    if not (cert.is_file() and key.is_file()):
        pytest.fail("the HTTPS tests need the certificate: run `make -C packages/python tls-cert`")
    return cert, key


@pytest.fixture
def tls_server(local_cert: tuple[Path, Path]) -> Iterator[int]:
    """Serve HTTPS on 127.0.0.1 with the local certificate; return the port. Each reply is `[]`."""
    cert, key = local_cert
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert, key)
    listener = socket.create_server(("127.0.0.1", 0))

    def run() -> None:
        """Answer each connection, and let a failed handshake end it."""
        while True:
            try:
                raw, _ = listener.accept()
            except OSError:
                return
            with (
                contextlib.suppress(OSError, ssl.SSLError),
                context.wrap_socket(raw, server_side=True) as tls,
            ):
                request = b""
                while b"\r\n\r\n" not in request:
                    chunk = tls.recv(1024)
                    if not chunk:
                        break
                    request += chunk
                tls.sendall(ANSWER)

    threading.Thread(target=run, daemon=True).start()
    yield int(listener.getsockname()[1])
    listener.close()


def test_a_certificate_the_client_trusts_gives_the_reply(
    local_cert: tuple[Path, Path],
    tls_server: int,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The client verifies the server's certificate against the trusted one and reads the reply."""
    real = ssl.create_default_context
    cert, _ = local_cert

    def trusting(*args: object, **kwargs: object) -> ssl.SSLContext:
        """Return the default context, trusting the local certificate."""
        del args, kwargs
        return real(cafile=str(cert))

    monkeypatch.setattr(http.ssl, "create_default_context", trusting)
    client = client_of("test.fn", f"https://127.0.0.1:{tls_server}", None, 5, None)
    assert get_json(client, "/x") == []


@pytest.mark.usefixtures("no_waits")
def test_a_certificate_nobody_trusts_is_network(tls_server: int) -> None:
    """The default trust store does not know the local certificate: the error is network."""
    client = client_of("test.fn", f"https://127.0.0.1:{tls_server}", None, 5, None)
    with pytest.raises(BrasilInterfaceApiError) as caught:
        get(client, "/x")
    assert caught.value.kind is ApiErrorKind.NETWORK


def test_the_client_context_refuses_tls_below_1_2() -> None:
    """DEC-340 and CodeQL py/insecure-protocol: the floor is TLS 1.2 on every Python version."""
    assert http.tls_context().minimum_version is ssl.TLSVersion.TLSv1_2
