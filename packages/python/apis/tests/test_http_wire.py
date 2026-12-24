# Copyright 2023-2026 Pietro Bondioli
"""The wire: base URLs as sent and refused, Retry-After on the wire, and broken replies."""

import contextlib
import socket
import threading
import time
from collections.abc import Callable, Iterator
from typing import Any, Final

import pytest

from brasil_interface_apis import http, ibge
from brasil_interface_apis.errors import ApiErrorKind
from brasil_interface_apis.http import client_of, get
from tests.support import MAX_SECONDS, Answer, Serve, client, failure

STALL_LIMIT: Final = 0.9  # a stalled error body, with a 1 s timeout, is decided before it


@pytest.mark.usefixtures("no_waits")
@pytest.mark.parametrize(
    "base_url",
    [
        "",
        "example.test",
        "/relative",
        "ftp://example.test",
        "https://",
        "https:host",
        "https:///host",
        "https://:443",
        "https://host:x",
        "https://host:99999",
        "http://example.test?",
        "http://example.test#",
        "https://example.test/?a=1",
        "https://example.test/#x",
    ],
)
def test_a_base_url_that_is_not_absolute_http_is_refused(base_url: str) -> None:
    """A base URL that is not absolute http or https with a host is invalid_argument."""
    err = failure(lambda: client_of("test.fn", base_url, None, 5, None))
    assert err.kind is ApiErrorKind.INVALID_ARGUMENT


@pytest.mark.parametrize(
    ("options", "field", "rule"),
    [
        ({"base_url": "http://h?"}, "baseUrl", "C-NET-2"),
        ({"base_url": 1}, "baseUrl", "C-OPT-2"),
        ({"user_agent": ""}, "userAgent", "C-NET-2"),
        ({"user_agent": 2}, "userAgent", "C-OPT-2"),
        ({"timeout": 0}, "timeout", "C-NET-2"),
    ],
)
def test_a_bad_option_names_its_spec_field(options: dict[str, Any], field: str, rule: str) -> None:
    """A bad option's error names the option by its spec (lowerCamel) name, and its function."""
    kwargs: dict[str, Any] = {"base_url": None, "timeout": 10, "user_agent": None, **options}
    err = failure(lambda: client_of("test.fn", "http://x", **kwargs))
    assert (err.kind, err.function, err.field, err.rule) == (
        ApiErrorKind.INVALID_ARGUMENT,
        "test.fn",
        field,
        rule,
    )


@pytest.mark.usefixtures("no_waits")
def test_a_reply_slower_than_the_timeout_is_a_timeout(serve: Serve) -> None:
    """The timeout covers the reply, so a server slow to answer times out."""
    base, _ = serve([Answer(200, "[]", delay=1.5)])
    started = time.monotonic()
    assert failure(lambda: get(client(base, timeout=0.2), "/x")).kind is ApiErrorKind.TIMEOUT
    assert time.monotonic() - started < MAX_SECONDS


def test_a_base_url_char_is_sent_as_given(serve: Serve) -> None:
    """DEC-348: every C-NET-2 character of the base URL but the backslash is sent as given."""
    base, recorder = serve([Answer(200, "[]")])
    odd = '/a{b}|^"<>`x'
    get(client_of("test.fn", base + odd, None, 5, None), "/y")
    assert recorder.requests == [(odd + "/y", f"brasil-interface/{http.VERSION}")]


@pytest.mark.parametrize(
    "base_url",
    ["HTTPS://h.example", "http://my_host.example:8080", "http://[::1]:8080"],
)
def test_a_scheme_in_any_ascii_case_and_a_host_with_underscore_or_ipv6_are_accepted(
    base_url: str,
) -> None:
    """DEC-349 and DEC-350: the scheme is ASCII in any case; `_` is allowed in a host."""
    assert client_of("test.fn", base_url, None, 5, None).base_url == base_url


@pytest.mark.parametrize("base_url", ["https://\u017f.example", "https://K\u212a.example"])
def test_a_non_ascii_letter_in_the_url_is_refused(base_url: str) -> None:
    """DEC-349: U+017F and U+212A never pass as ASCII letters."""
    assert failure(lambda: client_of("test.fn", base_url, None, 5, None)).kind is (
        ApiErrorKind.INVALID_ARGUMENT
    )


@pytest.mark.parametrize(
    "base_url",
    [
        "http://someone:secret-pass@127.0.0.1:8080",
        "http://@127.0.0.1:8080",
        "http://127.0.0.1:8080\\@127.0.0.2:1",
        "http://127.0.0.1:8080/a/../b",
        "http://127.0.0.1:8080/a/%2e%2E/b",
        "http://127.0.0.1:8080/./b",
        "http://127.0.0.1:/",
        "http://127.0.0.1:080",
        "http://127%2e0.0.1:8080",
        "http://[fe80::1%25eth0]:8080",
        "http://[abc]:80",
        "http://[::1]x:80",
        "http://[1.2.3.4]:80",
        "http://[::1:80",
        "http://h]:80",
    ],
)
def test_a_base_url_that_names_another_host_or_carries_user_info_is_refused(base_url: str) -> None:
    """DEC-348, DEC-350: refused before any request, and no error shows the user info."""
    err = failure(lambda: client_of("test.fn", base_url, None, 5, None))
    assert err.kind is ApiErrorKind.INVALID_ARGUMENT
    assert "secret" not in str(err)
    assert err.__cause__ is None


@pytest.fixture
def reply_server() -> Iterator[Callable[[bytes], tuple[str, list[bytes]]]]:
    """Return a factory: a server that answers each connection with these bytes, then hangs up.

    The factory gives the URL and the requests the server got, one entry per connection.
    """
    listeners: list[socket.socket] = []

    def start(reply: bytes) -> tuple[str, list[bytes]]:
        listener = socket.create_server(("127.0.0.1", 0))
        listeners.append(listener)
        seen: list[bytes] = []

        def run() -> None:
            """Answer each connection with the scripted bytes."""
            while True:
                try:
                    conn, _ = listener.accept()
                except OSError:
                    return
                with conn:
                    request = b""
                    while b"\r\n\r\n" not in request:
                        chunk = conn.recv(1024)
                        if not chunk:
                            break
                        request += chunk
                    seen.append(request)
                    with contextlib.suppress(OSError):
                        conn.sendall(reply)

        threading.Thread(target=run, daemon=True).start()
        return f"http://127.0.0.1:{listener.getsockname()[1]}", seen

    yield start
    for listener in listeners:
        listener.close()


@pytest.mark.usefixtures("no_waits")
def test_a_body_shorter_than_content_length_is_network_after_the_retries(
    reply_server: Callable[[bytes], tuple[str, list[bytes]]],
) -> None:
    """DEC-340: a body cut short is network, never a value; the GET retries apply."""
    url, seen = reply_server(
        b"HTTP/1.1 200 OK\r\nContent-Length: 100\r\nConnection: close\r\n\r\n[1,2",
    )
    assert failure(lambda: get(client(url), "/x")).kind is ApiErrorKind.NETWORK
    assert len(seen) == len(http.WAITS) + 1


@pytest.mark.usefixtures("no_waits")
def test_a_chunked_body_without_its_last_chunk_is_network(
    reply_server: Callable[[bytes], tuple[str, list[bytes]]],
) -> None:
    """DEC-340: a chunked body that ends before its zero-length chunk is network."""
    url, seen = reply_server(
        b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n3\r\n[1,\r\n",
    )
    assert failure(lambda: get(client(url), "/x")).kind is ApiErrorKind.NETWORK
    assert len(seen) == len(http.WAITS) + 1


@pytest.mark.parametrize(
    ("status", "kind"),
    [(429, ApiErrorKind.RATE_LIMITED), (500, ApiErrorKind.UPSTREAM)],
)
def test_an_error_whose_body_stalls_is_decided_by_its_status_at_once(
    reply_server: Callable[[bytes], tuple[str, list[bytes]]],
    status: int,
    kind: ApiErrorKind,
) -> None:
    """DEC-340: the status decides once the headers are in; a stalled body does not delay it."""
    url, seen = reply_server(
        f"HTTP/1.1 {status} X\r\nRetry-After: 7\r\nContent-Length: 100\r\n\r\nx".encode(),
    )
    started = time.monotonic()
    err = failure(lambda: get(client(url, 1), "/x"))
    assert err.kind is kind
    assert time.monotonic() - started < STALL_LIMIT
    assert len(seen) == 1


def test_two_retry_after_headers_give_no_wait(
    reply_server: Callable[[bytes], tuple[str, list[bytes]]],
) -> None:
    """DEC-343: two Retry-After headers in one reply give no retryAfter."""
    url, _ = reply_server(
        b"HTTP/1.1 429 X\r\nRetry-After: 5\r\nRetry-After: 9\r\nContent-Length: 0\r\n"
        b"Connection: close\r\n\r\n",
    )
    assert failure(lambda: get(client(url), "/x")).retry_after is None


def test_a_body_that_starts_with_a_byte_order_mark_is_upstream(serve: Serve) -> None:
    """DEC-341: the byte order mark stays in the text, so the body does not parse: upstream."""
    url, _ = serve([Answer(200, "\ufeff[]")])
    assert failure(lambda: ibge.list_regions(base_url=url)).kind is ApiErrorKind.UPSTREAM
