# Copyright 2023-2026 Pietro Bondioli
"""The client's HTTP: options, Retry-After forms, retries, redirects and the whole-reply timeout."""

import email.utils
import socket
import time
from collections.abc import Callable
from typing import Any, Final

import pytest

from brasil_interface_apis import http
from brasil_interface_apis.errors import ApiErrorKind, BrasilInterfaceApiError
from brasil_interface_apis.http import Client, client_of, get
from tests.support import Answer, Recorder

Serve = Callable[[list[Answer]], tuple[str, Recorder]]
SKEW: Final = 2  # seconds of clock drift the date test allows
WAIT: Final = 30  # the Retry-After seconds the 429 test sends
MAX_SECONDS: Final = 3  # a slow reply, with 3 tries at 0.2 s each, must give up well before this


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
    [("30", 30), ("0", 0), ("soon", None), ("", None), (None, None)],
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
    """Only 502, 503 and 504 are retried."""
    base, recorder = serve([Answer(500)])
    assert failure(lambda: get(client(base), "/x")).kind is ApiErrorKind.UPSTREAM
    assert len(recorder.requests) == 1


def test_429_raises_rate_limited_with_its_wait(serve: Serve) -> None:
    """A 429 is not retried, and carries the Retry-After seconds."""
    base, recorder = serve([Answer(429, "", {"retry-after": str(WAIT)})])
    err = failure(lambda: get(client(base), "/x"))
    assert err.kind is ApiErrorKind.RATE_LIMITED
    assert err.retry_after == WAIT
    assert len(recorder.requests) == 1


@pytest.mark.usefixtures("no_waits")
def test_a_closed_port_is_a_network_error() -> None:
    """Nothing listening is a network error, after the retries."""
    probe = socket.socket()
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
    probe.close()
    assert failure(lambda: get(client(f"http://127.0.0.1:{port}"), "/x")).kind is (
        ApiErrorKind.NETWORK
    )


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
    ],
)
def test_a_base_url_that_is_not_absolute_http_is_refused(base_url: str) -> None:
    """A base URL that is not absolute http or https with a host is invalid_argument."""
    err = failure(lambda: client_of("test.fn", base_url, None, 5, None))
    assert err.kind is ApiErrorKind.INVALID_ARGUMENT


@pytest.mark.usefixtures("no_waits")
def test_a_reply_slower_than_the_timeout_is_a_timeout(serve: Serve) -> None:
    """The timeout covers the reply, so a server slow to answer times out."""
    base, _ = serve([Answer(200, "[]", delay=1.0)])
    started = time.monotonic()
    assert failure(lambda: get(client(base, timeout=0.2), "/x")).kind is ApiErrorKind.TIMEOUT
    assert time.monotonic() - started < MAX_SECONDS
