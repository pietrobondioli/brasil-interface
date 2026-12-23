# Copyright 2023-2026 Pietro Bondioli
"""The client's HTTP: options, Retry-After forms, retries, redirects and the whole-reply timeout."""

import calendar
import contextlib
import email.utils
import socket
import threading
import time
import urllib.parse
from collections.abc import Callable, Iterator
from http.client import HTTPConnection
from typing import Any, Final

import pytest

from brasil_interface_apis import http, ibge
from brasil_interface_apis.errors import ApiErrorKind, BrasilInterfaceApiError
from brasil_interface_apis.http import Client, client_of, get, get_json
from tests.support import Answer, Serve

SKEW: Final = 2  # seconds of clock drift the date test allows
BODY_LIMIT: Final = 10_485_760  # 10 MiB: a 2xx body over this is upstream (DEC-340)
WAIT: Final = 30  # the Retry-After seconds the 429 test sends
MAX_SECONDS: Final = 3  # a slow reply, with 3 tries at 0.2 s each, must give up well before this
TRICKLE_BYTES: Final = 30  # the body of the trickle test, one byte at a time
TRICKLE_GAP: Final = 0.1  # seconds between bytes: under the socket timeout, so the deadline cuts
TRICKLE_LIMIT: Final = 0.9  # the timeout is 0.5 s; a deadline floored at 1 s would miss this
STALL_LIMIT: Final = 0.9  # a stalled error body, with a 1 s timeout, is decided before it
TLS_TRICKLES: Final = (
    50  # bytes of a TLS handshake that trickles in, one every TRICKLE_GAP: 5 s in all
)
TLS_LIMIT: Final = (
    2.5  # the timeout is 1 s; a handshake left to run would take the 5 s of the trickle
)


@pytest.fixture
def no_waits(monkeypatch: pytest.MonkeyPatch) -> None:
    """Skip the retry waits, which the conformance cases keep real."""

    def skip(_seconds: float) -> None:
        """Return at once, instead of waiting."""

    monkeypatch.setattr(http.time, "sleep", skip)


def client(base: str, timeout: float = 5) -> Client:
    """Return a client for the local server."""
    return client_of("test.fn", base, None, timeout, None)


def failure(call: Callable[[], object]) -> BrasilInterfaceApiError:
    """Return the error a call raises. A call that does not fail fails the test."""
    with pytest.raises(BrasilInterfaceApiError) as caught:
        call()
    return caught.value


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        ("30", 30),
        ("0", 0),
        ("soon", None),
        ("", None),
        (None, None),
        ("\n30", None),
        ("x7", None),
        ("X7", None),
    ],
)
def test_retry_after_seconds_and_garbage(header: str | None, expected: int | None) -> None:
    """Seconds are read as a whole number; anything else in neither form gives no wait."""
    assert http.retry_after(header) == expected


def test_retry_after_future_and_past_dates() -> None:
    """An HTTP date gives the seconds from now, and a date in the past gives 0."""
    later = email.utils.formatdate(time.time() + 120, usegmt=True)
    earlier = email.utils.formatdate(time.time() - 120, usegmt=True)
    wait = http.retry_after(later)
    assert wait is not None
    assert abs(wait - 120) <= SKEW
    assert http.retry_after(earlier) == 0


def test_retry_after_date_that_names_no_day_gives_no_wait() -> None:
    """A date in the HTTP form that names no real day gives no wait, not a crash."""
    assert http.retry_after("Xxx, 99 Foo 2020 99:99:99 GMT") is None


DAYS: Final = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
LONG_DAYS: Final = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
MONTHS: Final = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def http_dates(instant: float) -> tuple[str, str, str]:
    """Return one instant in the three HTTP date forms, with the English names (RFC 9110)."""
    t = time.gmtime(instant)
    clock = f"{t.tm_hour:02d}:{t.tm_min:02d}:{t.tm_sec:02d}"
    month = MONTHS[t.tm_mon - 1]
    return (
        f"{DAYS[t.tm_wday]}, {t.tm_mday:02d} {month} {t.tm_year} {clock} GMT",
        f"{LONG_DAYS[t.tm_wday]}, {t.tm_mday:02d}-{month}-{t.tm_year % 100:02d} {clock} GMT",
        f"{DAYS[t.tm_wday]} {month} {t.tm_mday:>2} {clock} {t.tm_year}",
    )


@pytest.mark.parametrize("form", range(3))
def test_each_http_date_form_gives_the_seconds_from_now(form: int) -> None:
    """All three forms of RFC 9110 give the wait, to the second."""
    wait = http.retry_after(http_dates(time.time() + WAIT)[form])
    assert wait is not None
    assert abs(wait - WAIT) <= SKEW


@pytest.mark.parametrize("form", range(3))
def test_each_http_date_form_in_the_past_gives_zero(form: int) -> None:
    """A date in the past gives 0 in every form."""
    assert http.retry_after(http_dates(time.time() - WAIT)[form]) == 0


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        ("Sunday, 06-Nov-94 08:49:37 GMT", 0),  # 1994: the two-digit year is read as the past
        ("Sun, 06 Nov 1994 08:49:37 GMT", 0),
        ("Sun Nov  6 08:49:37 1994", 0),
        ("\t Sun, 06 Nov 1994 08:49:37 GMT \t", 0),  # spaces and tabs around are not part of it
        ("\n7", None),  # only spaces and tabs are trimmed, not a line break
        (" \t30 \t", 30),
        ("99999999999999999999", None),  # more than 18 digits is no wait at all
        ("Sun, 31 Feb 2027 08:49:37 GMT", None),  # no such day
        ("Sun, 06 Nov 1994 24:00:00 GMT", None),  # no such time
        ("Sun Nov 6 08:49:37 1994", None),  # asctime pads the day to two places
        ("Wed, 21 Out 2015 07:28:00 GMT", None),  # Portuguese month: not the English form
        ("Sun, 06 Nov 1994 08:49:37", None),  # the GMT is required
        ("2147483647", 2147483647),  # the largest count DEC-343 allows
        ("2147483648", None),  # one more second than the cap: no wait
        ("4294967296", None),
        ("Sun, 06 Nov 9999 08:49:37 GMT", None),  # a date past the cap gives no wait
        ("Sun, 29 Feb 2027 08:49:37 GMT", None),  # 2027 is a common year
        ("Sun, 29 Feb 2000 08:49:37 GMT", 0),  # 2000 is a leap year: a past date
        ("Sun, 06 Nov 1994 08:49:60 GMT", None),  # a leap second is refused (DEC-344)
        ("Sun, 06 Nov 1994 08:60:00 GMT", None),
    ],
)
def test_retry_after_forms_and_their_limits(header: str, expected: int | None) -> None:
    """Retry-After is read in the three forms, with English names and no locale or zone."""
    assert http.retry_after(header) == expected


@pytest.mark.parametrize(
    "options",
    [
        {"base_url": 1},
        {"user_agent": 2},
        {"timeout": 0},
        {"timeout": -1},
        {"timeout": True},
        {"timeout": "10"},
        {"timeout": float("nan")},
        {"timeout": float("inf")},
    ],
)
def test_bad_client_options_are_refused_before_any_request(options: dict[str, Any]) -> None:
    """A bad option is invalid_argument, whatever the call."""
    kwargs: dict[str, Any] = {"base_url": None, "timeout": 10, "user_agent": None, **options}
    err = failure(lambda: client_of("test.fn", "http://x", **kwargs))
    assert err.kind is ApiErrorKind.INVALID_ARGUMENT


def test_client_defaults_trailing_slash_and_clamp() -> None:
    """Defaults fill in, one final slash is dropped, and a huge timeout is clamped."""
    got = client_of("test.fn", "http://x.test/", None, 10, None)
    assert got == Client("test.fn", "http://x.test", 10.0, f"brasil-interface/{http.VERSION}")
    assert client_of("test.fn", "http://x", None, 1e300, None).timeout == http.MAX_TIMEOUT
    assert (
        client_of("test.fn", "https://h.test:8443/", None, 5, None).base_url
        == "https://h.test:8443"
    )


def test_each_request_names_the_user_agent(serve: Serve) -> None:
    """The request carries the client's User-Agent."""
    base, recorder = serve([Answer(200, "{}")])
    get(client(base), "/x?a=1&b=2")
    assert recorder.requests == [("/x?a=1&b=2", f"brasil-interface/{http.VERSION}")]


def test_each_request_asks_for_json(serve: Serve) -> None:
    """The request sends Accept: application/json."""
    base, recorder = serve([Answer(200, "{}")])
    get(client(base), "/x")
    assert recorder.accepts == ["application/json"]


@pytest.mark.usefixtures("no_waits")
def test_a_body_that_is_not_utf8_raises_upstream_without_retry(serve: Serve) -> None:
    """DEC-341: a 2xx body that is not valid UTF-8 is upstream, sent once, never replaced."""
    base, recorder = serve([Answer(200, b'["\xff"]')])
    assert failure(lambda: get(client(base), "/x")).kind is ApiErrorKind.UPSTREAM
    assert len(recorder.requests) == 1


@pytest.mark.usefixtures("no_waits")
def test_a_body_over_10_mib_raises_upstream_without_retry(serve: Serve) -> None:
    """DEC-340: a 2xx or 404 body over 10 MiB is upstream, sent once."""
    big = b"[" + b" " * BODY_LIMIT + b"]"
    base, recorder = serve([Answer(200, big)])
    assert failure(lambda: get(client(base), "/x")).kind is ApiErrorKind.UPSTREAM
    assert len(recorder.requests) == 1
    base, _ = serve([Answer(404, big)])
    assert failure(lambda: get_json(client(base), "/x")).kind is ApiErrorKind.UPSTREAM


@pytest.mark.usefixtures("no_waits")
def test_a_404_body_that_is_not_utf8_raises_upstream(serve: Serve) -> None:
    """DEC-341: a 404 body is read too, so bytes that are not UTF-8 are upstream."""
    base, _ = serve([Answer(404, b'{"erro": "\xff"}')])
    assert failure(lambda: get_json(client(base), "/x")).kind is ApiErrorKind.UPSTREAM


@pytest.mark.usefixtures("no_waits")
def test_a_slow_dns_lookup_counts_against_the_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    """DEC-346: the lookup is inside the deadline, so a DNS that never answers times out in time."""

    def slow_lookup(*_args: object, **_kwargs: object) -> list[object]:
        """Take longer than the timeout, then fail."""
        threading.Event().wait(1.5)
        msg = "slow"
        raise socket.gaierror(msg)

    monkeypatch.setattr(socket, "getaddrinfo", slow_lookup)
    started = time.monotonic()
    err = failure(lambda: get(client("http://slow.test", timeout=0.3), "/x"))
    assert err.kind is ApiErrorKind.TIMEOUT
    assert time.monotonic() - started < MAX_SECONDS


@pytest.mark.usefixtures("no_waits")
def test_a_lookup_that_fails_at_once_is_a_network_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """A name the resolver refuses at once is a network error, retried like any other."""

    def refused(*_args: object, **_kwargs: object) -> list[object]:
        """Fail at once, without waiting."""
        msg = "no such host"
        raise socket.gaierror(msg)

    monkeypatch.setattr(socket, "getaddrinfo", refused)
    assert failure(lambda: get(client("http://nowhere.test"), "/x")).kind is ApiErrorKind.NETWORK


@pytest.mark.usefixtures("no_waits")
def test_a_lookup_that_answers_after_the_deadline_sends_no_request(
    serve: Serve,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DEC-346: an address that comes back after the deadline is a timeout, with no connection."""
    base, recorder = serve([Answer()])
    port = urllib.parse.urlsplit(base).port or 80

    def late(_host: str, _port: int, _wait: float) -> object:
        """Answer with the server's address, after the deadline has passed."""
        threading.Event().wait(0.4)
        return socket.getaddrinfo("127.0.0.1", port, type=socket.SOCK_STREAM)

    monkeypatch.setattr(http, "_lookup", late)
    started = time.monotonic()
    err = failure(lambda: get(client(base, timeout=0.2), "/x"))
    assert err.kind is ApiErrorKind.TIMEOUT
    assert recorder.requests == []
    assert time.monotonic() - started < MAX_SECONDS


@pytest.mark.parametrize(("years", "ahead"), [(50, True), (51, False)])
def test_a_two_digit_year_is_ahead_for_fifty_years_and_no_more(years: int, *, ahead: bool) -> None:
    """A two-digit year is ahead up to 50 years on, and reads as 100 years back beyond that."""
    instant = calendar.timegm((time.gmtime().tm_year + years, 1, 1, 0, 0, 0))
    wait = http.retry_after(http_dates(instant)[1])
    if ahead:
        assert wait is not None
        assert abs(wait - (instant - time.time())) <= SKEW
    else:
        assert wait == 0


def test_a_redirect_is_not_followed(serve: Serve) -> None:
    """A 3xx raises upstream at once, with no second request (C-NET-6)."""
    base, recorder = serve([Answer(302, "", {"location": "/elsewhere"})])
    assert failure(lambda: get(client(base), "/x")).kind is ApiErrorKind.UPSTREAM
    assert len(recorder.requests) == 1


@pytest.mark.usefixtures("no_waits")
def test_502_is_retried_twice_then_raised(serve: Serve) -> None:
    """A 502 on every try is retried twice, then the last failure is raised."""
    base, recorder = serve([Answer(502)])
    assert failure(lambda: get(client(base), "/x")).kind is ApiErrorKind.UPSTREAM
    assert len(recorder.requests) == 1 + len(http.WAITS)


@pytest.mark.usefixtures("no_waits")
def test_a_retry_that_succeeds_returns_the_reply(serve: Serve) -> None:
    """A 503 followed by a 200 gives the 200."""
    base, recorder = serve([Answer(503), Answer(200, "[]")])
    assert get(client(base), "/x").text == "[]"
    assert [path for path, _ in recorder.requests] == ["/x", "/x"]


@pytest.mark.usefixtures("no_waits")
def test_500_is_not_retried(serve: Serve) -> None:
    """Only 502, 503 and 504 are retried, and the failure carries its rule."""
    base, recorder = serve([Answer(500)])
    err = failure(lambda: get(client(base), "/x"))
    assert (err.kind, err.rule) == (ApiErrorKind.UPSTREAM, "C-ERR-2")
    assert len(recorder.requests) == 1


def test_429_raises_rate_limited_with_its_wait(serve: Serve) -> None:
    """A 429 is not retried, and carries the Retry-After seconds and its rule."""
    base, recorder = serve([Answer(429, "", {"retry-after": str(WAIT)})])
    err = failure(lambda: get(client(base), "/x"))
    assert (err.kind, err.rule, err.retry_after) == (ApiErrorKind.RATE_LIMITED, "C-ERR-2", WAIT)
    assert len(recorder.requests) == 1


def test_a_404_from_get_json_is_not_found(serve: Serve) -> None:
    """A 404 is not_found for a JSON call, naming its function and rule."""
    base, _ = serve([Answer(404, "{}")])
    err = failure(lambda: get_json(client(base), "/x"))
    assert (err.kind, err.function, err.rule) == (ApiErrorKind.NOT_FOUND, "test.fn", "C-ERR-2")


@pytest.fixture
def raw_server() -> Iterator[Callable[[Callable[[socket.socket], None]], int]]:
    """Return a factory: a raw TCP server whose each connection goes to the given handler."""
    listener = socket.create_server(("127.0.0.1", 0))
    done = threading.Event()

    def accept_all(handle: Callable[[socket.socket], None]) -> None:
        """Hand each connection to the handler, after reading the request."""
        while not done.is_set():
            try:
                conn, _ = listener.accept()
            except OSError:
                return
            with conn, contextlib.suppress(OSError):
                conn.recv(4096)
                handle(conn)

    def start(handle: Callable[[socket.socket], None]) -> int:
        threading.Thread(target=accept_all, args=(handle,), daemon=True).start()
        port: int = listener.getsockname()[1]
        return port

    yield start
    done.set()
    listener.close()


def test_each_connection_is_closed_after_a_keep_alive_reply(
    raw_server: Callable[[Callable[[socket.socket], None]], int],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A reply that keeps the connection open is closed by the client once it is read."""
    closed: list[HTTPConnection] = []
    close = HTTPConnection.close

    def record(self: HTTPConnection) -> None:
        """Note the close, then close for real."""
        closed.append(self)
        close(self)

    monkeypatch.setattr(HTTPConnection, "close", record)
    port = raw_server(lambda conn: conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\n[]"))
    get(client(f"http://127.0.0.1:{port}"), "/x")
    assert len(closed) == 1


def test_a_body_that_trickles_in_is_cut_off_at_the_timeout(
    raw_server: Callable[[Callable[[socket.socket], None]], int],
) -> None:
    """The timeout covers the whole reply: a body still arriving at the deadline is a timeout."""

    def trickle(conn: socket.socket) -> None:
        """Send the body one byte at a time, each within the socket timeout."""
        conn.sendall(f"HTTP/1.1 200 OK\r\nContent-Length: {TRICKLE_BYTES}\r\n\r\n".encode())
        for _ in range(TRICKLE_BYTES):
            time.sleep(TRICKLE_GAP)
            conn.sendall(b"x")

    port = raw_server(trickle)
    started = time.monotonic()
    err = failure(
        lambda: get(client(f"http://127.0.0.1:{port}", 0.5), "/x", attempt=len(http.WAITS)),
    )
    assert err.kind is ApiErrorKind.TIMEOUT
    assert time.monotonic() - started < TRICKLE_LIMIT


def test_a_tls_handshake_that_trickles_in_is_cut_off_at_the_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DEC-346: a TLS handshake still running at the deadline is cut short."""

    def trickle(listener: socket.socket) -> None:
        """Send a byte every TRICKLE_GAP seconds, until the client hangs up."""
        conn, _ = listener.accept()
        with conn, contextlib.suppress(OSError):
            for _ in range(TLS_TRICKLES):
                time.sleep(TRICKLE_GAP)
                conn.sendall(b"x")

    class Handshake:
        """Stands in for TLS: reads until the connection ends, as a slow handshake does."""

        def wrap_socket(self, sock: socket.socket, server_hostname: str) -> socket.socket:
            """Read until the connection is cut short, then fail the handshake."""
            while sock.recv(1):
                pass
            msg = f"the handshake with {server_hostname} was cut short"
            raise OSError(msg)

    monkeypatch.setattr(http.ssl, "create_default_context", Handshake)
    listener = socket.create_server(("127.0.0.1", 0))
    try:
        threading.Thread(target=trickle, args=(listener,), daemon=True).start()
        port: int = listener.getsockname()[1]
        started = time.monotonic()
        err = failure(
            lambda: get(client(f"https://127.0.0.1:{port}", 1), "/x", attempt=len(http.WAITS)),
        )
    finally:
        listener.close()
    assert err.kind is ApiErrorKind.TIMEOUT
    assert time.monotonic() - started < TLS_LIMIT


def test_a_closed_port_is_a_network_error() -> None:
    """Nothing listening is a network error, after the retries, with its rule."""
    probe = socket.socket()
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
    probe.close()
    err = failure(lambda: get(client(f"http://127.0.0.1:{port}"), "/x", attempt=len(http.WAITS)))
    assert (err.kind, err.rule) == (ApiErrorKind.NETWORK, "C-ERR-2")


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
