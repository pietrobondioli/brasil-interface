# Copyright 2023-2026 Pietro Bondioli
"""The clients' HTTP: GET with C-NET-3 retries, the C-NET-2 timeout, no redirects (C-NET-6)."""

import contextlib
import http.client
import json
import math
import os
import re
import socket
import ssl
import threading
import time
import urllib.parse
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Final, cast

from brasil_interface_apis.errors import ApiErrorKind, BrasilInterfaceApiError, bad_argument

VERSION: Final = "0.1.0"
DEFAULT_TIMEOUT: Final = 10
# Longer timeouts fail in the threading and socket layers. A limit this long never fires anyway.
MAX_TIMEOUT: Final = 1e8
WAITS: Final = (1, 2)  # seconds before the first and the second retry (C-NET-3)
RETRY_STATUS: Final = (502, 503, 504)
SUCCESS: Final = range(200, 300)
BAD_REQUEST_STATUS: Final = 400
NOT_FOUND_STATUS: Final = 404
RATE_LIMIT_STATUS: Final = 429
# Printable ASCII and not only spaces: a line break would start another header (C-NET-2).
USER_AGENT: Final = re.compile(r" *[!-~][ -~]*")
# U+0021 to U+007E without the backslash, which names another host in some languages (DEC-348).
URL_CHARACTERS: Final = re.compile(r"[!-\[\]-~]+")
PORT_TEXT: Final = re.compile(r":(?P<port>[^:\]]*)\Z")  # what follows the last `:` of an authority
PORT: Final = re.compile(r"[1-9][0-9]{0,4}")  # 1 to 5 digits, no leading zero (DEC-350)
MAX_PORT: Final = 65_535
# `.` or `..`, with or without percent-encoding
DOT_SEGMENT: Final = re.compile(r"(?:\.|%2[eE]){1,2}")
DIGITS: Final = re.compile(r"[0-9]+")
MAX_WAIT: Final = 2_147_483_647  # the largest Retry-After wait, in seconds (DEC-343)
DEADLINE_PASSED: Final = "the deadline has passed"
MAX_BODY: Final = 10_485_760  # a 2xx or 404 body over this, before decoding, is upstream (DEC-340)
NOT_FOUND_OR_OK: Final = (*SUCCESS, NOT_FOUND_STATUS)
MONTHS: Final = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
FULL_YEAR_DIGITS: Final = 4
# The three HTTP date forms of RFC 9110 section 5.6.7, with English names only (never the locale's).
_DAY: Final = "(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)"
_LONG_DAY: Final = "(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)"
_MONTH: Final = "(?P<month>" + "|".join(MONTHS) + ")"
_CLOCK: Final = "(?P<hour>[0-9]{2}):(?P<minute>[0-9]{2}):(?P<second>[0-9]{2})"
HTTP_DATE_FORMS: Final = (
    re.compile(rf"{_DAY}, (?P<day>[0-9]{{2}}) {_MONTH} (?P<year>[0-9]{{4}}) {_CLOCK} GMT"),
    re.compile(rf"{_LONG_DAY}, (?P<day>[0-9]{{2}})-{_MONTH}-(?P<year>[0-9]{{2}}) {_CLOCK} GMT"),
    re.compile(rf"{_DAY} {_MONTH} (?P<day>[ 0-9][0-9]) {_CLOCK} (?P<year>[0-9]{{4}})"),
)


@dataclass(frozen=True, slots=True)
class Client:
    """Where and how one call sends its requests. `fn` is the spec id its errors carry."""

    fn: str
    base_url: str
    timeout: float
    user_agent: str


@dataclass(frozen=True, slots=True)
class Reply:
    """One reply: its status, its body text, and the Retry-After seconds it gives, if any."""

    status: int
    text: str
    retry_after: int | None = None


@dataclass(frozen=True, slots=True)
class Refusal:
    """The field and rule of a value the service refuses with 400: invalid_input (brasilApi.R2)."""

    field: str
    rule: str


def _option(fn: str, name: str, value: object, default: str) -> str:
    """Return a text option, or the default when absent. Any other type is invalid_argument."""
    if value is None:
        return default
    if not isinstance(value, str):
        raise bad_argument(fn, name, "C-OPT-2", f"{name} must be a string")
    return value


def _names_one_host(url: str) -> bool:
    """Return False for user info, a `%` host, a bad port or a dot segment (DEC-348, DEC-350).

    Each is refused before any request, and the error never shows the user info.
    """
    authority, *path = url.split("//", 1)[1].split("/")
    if "@" in authority or "%" in authority:
        return False
    port = PORT_TEXT.search(authority)
    if port is not None and (PORT.fullmatch(port["port"]) is None or int(port["port"]) > MAX_PORT):
        return False
    return not any(DOT_SEGMENT.fullmatch(segment) for segment in path)


def _absolute_http(url: str) -> bool:
    """Return whether a URL is absolute http or https, with a host and a valid port (C-NET-2).

    No `?` or `#`: the request path is added at the end.
    """
    if URL_CHARACTERS.fullmatch(url) is None or "?" in url or "#" in url:
        return False
    try:
        parts = urllib.parse.urlsplit(url)
        port = parts.port  # ValueError for a port that is no number, or is above 65535
    except ValueError:
        return False
    return (
        parts.scheme in ("http", "https")
        and bool(parts.hostname)
        and port != 0
        and _names_one_host(url)
    )


def client_of(
    fn: str,
    default_url: str,
    base_url: str | None,
    timeout: float | None,
    user_agent: str | None,
) -> Client:
    """Return the client for a call, or raise invalid_argument for a bad option (C-NET-2)."""
    url = _option(fn, "baseUrl", base_url, default_url)
    agent = _option(fn, "userAgent", user_agent, f"brasil-interface/{VERSION}")
    seconds = DEFAULT_TIMEOUT if timeout is None else timeout
    if type(seconds) not in (int, float):
        raise bad_argument(fn, "timeout", "C-OPT-2", "timeout must be a number of seconds")
    if not 0 < seconds < math.inf:
        raise bad_argument(fn, "timeout", "C-NET-2", "timeout must be a number of seconds above 0")
    if not _absolute_http(url):
        raise bad_argument(
            fn,
            "baseUrl",
            "C-NET-2",
            "baseUrl must be an absolute http or https URL",
        )
    if USER_AGENT.fullmatch(agent) is None:
        raise bad_argument(fn, "userAgent", "C-NET-2", "userAgent must be printable ASCII")
    return Client(fn, url.removesuffix("/"), min(float(seconds), MAX_TIMEOUT), agent)


def _full_year(two_digits: int) -> int:
    """Return the year a two-digit year means: this century, or the last if 50+ years ahead."""
    now = datetime.now(UTC).year
    near = now - now % 100 + two_digits
    return near - 100 if near > now + 50 else near


def _http_date(value: str) -> datetime | None:
    """Return the instant of an HTTP date in one of its three forms, or None for any other text."""
    found = next((m for form in HTTP_DATE_FORMS if (m := form.fullmatch(value))), None)
    if found is None:
        return None
    year = int(found["year"])
    if len(found["year"]) != FULL_YEAR_DIGITS:
        year = _full_year(year)
    try:
        return datetime(
            year,
            MONTHS.index(found["month"]) + 1,
            int(found["day"]),
            int(found["hour"]),
            int(found["minute"]),
            int(found["second"]),
            tzinfo=UTC,
        )
    except ValueError:  # a day or time that does not exist, such as 31 February
        return None


def _wait(seconds: int) -> int | None:
    """Return a wait in seconds, or None above the cap (DEC-343)."""
    return seconds if seconds <= MAX_WAIT else None


def retry_after(header: str | None) -> int | None:
    """Return the seconds a Retry-After header asks for, or None in neither form (C-NET-3)."""
    value = (header or "").strip(" \t")
    if DIGITS.fullmatch(value) is not None:
        count = value.lstrip("0") or "0"  # int() refuses a count of more than 4300 digits
        return _wait(int(count)) if len(count) <= len(str(MAX_WAIT)) else None
    when = _http_date(value)
    if when is None:
        return None
    return _wait(max(0, round(when.timestamp() - time.time())))


def tls_context() -> ssl.SSLContext:
    """Return the default TLS context, with TLS 1.2 as the lowest version (C-NET-2, DEC-340).

    The default context allows TLS 1.0 and 1.1 on some Python versions, so the floor is set here.
    """
    context = ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    return context


def connection_for(url: urllib.parse.SplitResult, timeout: float) -> http.client.HTTPConnection:
    """Return a connection object for the URL, with no socket yet. client_of checked the URL."""
    host = url.hostname or ""
    if url.scheme == "https":
        return http.client.HTTPSConnection(host, url.port, timeout=timeout, context=tls_context())
    return http.client.HTTPConnection(host, url.port, timeout=timeout)


def _left(deadline: float) -> float:
    """Return the seconds to the deadline. Raise TimeoutError once it has passed (DEC-346)."""
    left = deadline - time.monotonic()
    if left <= 0:
        raise TimeoutError(DEADLINE_PASSED)
    return left


type Address = tuple[
    socket.AddressFamily,
    socket.SocketKind,
    int,
    str,
    tuple[str, int] | tuple[str, int, int, int] | tuple[int, bytes],
]


def _lookup(host: str, port: int, wait: float) -> Sequence[Address]:
    """Return the addresses of a host, waiting at most `wait` seconds (DEC-346).

    The lookup runs in a daemon thread: getaddrinfo cannot be cancelled, so one still running at
    the deadline is left to finish on its own, and the caller gets a TimeoutError.
    """
    found: list[Sequence[Address] | Exception] = []

    def resolve() -> None:
        """Store the addresses, or the error, for the caller."""
        try:
            found.append(socket.getaddrinfo(host, port, type=socket.SOCK_STREAM))
        # ValueError: a name the resolver refuses, such as a label over 63 bytes
        except (OSError, ValueError) as error:
            found.append(error)

    thread = threading.Thread(target=resolve, daemon=True)
    thread.start()
    thread.join(wait)
    if not found:
        msg = f"the lookup of {host} is still running"
        raise TimeoutError(msg)
    result = found[0]
    if isinstance(result, Exception):
        raise result
    return result


def _connect(addresses: Sequence[Address], deadline: float) -> socket.socket:
    """Connect to the first address that answers, each attempt within the time left (DEC-346)."""
    error = OSError("no address for the host")
    for family, kind, proto, _, address in addresses:
        sock = socket.socket(family, kind, proto)
        try:
            sock.settimeout(_left(deadline))
            sock.connect(address)
        except OSError as failed:
            sock.close()
            error = failed
        else:
            return sock
    raise error


def _interrupt(sock: socket.socket) -> None:
    """Cut the socket short when the deadline passes, so a read in progress returns."""
    with contextlib.suppress(OSError):
        sock.shutdown(socket.SHUT_RDWR)


def _text(fn: str, body: bytes) -> str:
    """Return a reply body as UTF-8, or raise upstream when it is over 10 MiB or not UTF-8."""
    if len(body) > MAX_BODY:
        msg = f"{fn}: the body is over 10 MiB"
        raise BrasilInterfaceApiError(ApiErrorKind.UPSTREAM, fn, msg, rule="C-ERR-2")
    try:
        return body.decode("utf-8")
    except UnicodeDecodeError:
        msg = f"{fn}: the body is not UTF-8"
        raise BrasilInterfaceApiError(ApiErrorKind.UPSTREAM, fn, msg, rule="C-ERR-2") from None


def _send(client: Client, path: str) -> Reply:
    """One request, no retry. Any status is a Reply; only a 2xx or 404 body is read (DEC-340)."""
    deadline = time.monotonic() + client.timeout
    url = urllib.parse.urlsplit(client.base_url + path)
    host, secure = url.hostname or "", url.scheme == "https"
    port = url.port or (443 if secure else 80)
    connection = connection_for(url, client.timeout)
    opened: list[socket.socket] = []  # every socket to close at the end
    timer: threading.Timer | None = None
    try:
        raw = _connect(_lookup(host, port, _left(deadline)), deadline)
        opened.append(raw)
        # The timer shuts the connection down at the deadline, TLS handshake included (DEC-346).
        # It uses a duplicate: wrap_socket takes the raw socket over before the handshake.
        cut = socket.socket(fileno=os.dup(raw.fileno()))
        opened.append(cut)
        timer = threading.Timer(_left(deadline), _interrupt, (cut,))
        timer.daemon = True
        timer.start()
        if secure:
            connection.sock = tls_context().wrap_socket(raw, server_hostname=host)
            opened.append(connection.sock)
        else:
            connection.sock = raw
        target = url.path + (f"?{url.query}" if url.query else "")
        headers = {"accept": "application/json", "user-agent": client.user_agent}
        connection.request("GET", target, headers=headers)
        # The `with` closes the response: closing only the connection leaves the socket open.
        with connection.getresponse() as response:
            seconds = retry_after(response.getheader("retry-after"))
            if response.status not in NOT_FOUND_OR_OK:
                return Reply(response.status, "", seconds)
            body = response.read(MAX_BODY + 1)  # read(n) ends quietly when the timer cuts it short
            if time.monotonic() >= deadline:
                raise TimeoutError(DEADLINE_PASSED)
            # fewer bytes than Content-Length: cut short
            if len(body) <= MAX_BODY and response.length:
                raise http.client.IncompleteRead(body)
            return Reply(response.status, _text(client.fn, body), seconds)
    except BrasilInterfaceApiError:
        raise
    except (OSError, http.client.HTTPException, ValueError) as error:
        kind = ApiErrorKind.TIMEOUT if time.monotonic() >= deadline else ApiErrorKind.NETWORK
        raise BrasilInterfaceApiError(
            kind,
            client.fn,
            f"{client.fn}: {kind}",
            rule="C-ERR-2",
        ) from error
    finally:
        if timer is not None:
            timer.cancel()
        connection.close()
        for sock in opened:
            sock.close()


def get(client: Client, path: str, refusal: Refusal | None = None, attempt: int = 0) -> Reply:
    """GET with the C-NET-3 retries. Gives a 2xx or 404 reply, and raises for anything else.

    A 400 with a `refusal` is the service refusing the caller's value: invalid_input (brasilApi.R2).
    """
    try:
        reply = _send(client, path)
    except BrasilInterfaceApiError as error:  # network or timeout, retried; upstream is not
        if error.kind is ApiErrorKind.UPSTREAM:
            raise
        failure = error
    else:
        if reply.status in SUCCESS or reply.status == NOT_FOUND_STATUS:
            return reply
        if reply.status == RATE_LIMIT_STATUS:
            msg = f"{client.fn}: HTTP 429"
            raise BrasilInterfaceApiError(
                ApiErrorKind.RATE_LIMITED,
                client.fn,
                msg,
                rule="C-ERR-2",
                retry_after=reply.retry_after,
            )
        if reply.status == BAD_REQUEST_STATUS and refusal is not None:
            failure = BrasilInterfaceApiError(
                ApiErrorKind.INVALID_INPUT,
                client.fn,
                f"{client.fn}: refused by the service",
                rule=refusal.rule,
                field=refusal.field,
            )
        else:
            failure = BrasilInterfaceApiError(
                ApiErrorKind.UPSTREAM,
                client.fn,
                f"{client.fn}: HTTP {reply.status}",
                rule="C-ERR-2",
            )
        if reply.status not in RETRY_STATUS:
            raise failure
    if attempt == len(WAITS):
        raise failure
    time.sleep(WAITS[attempt])
    return get(client, path, refusal, attempt + 1)


@dataclass(frozen=True, slots=True)
class JsonNumber:
    """A JSON number that is not an integer, as the text it was written in (`1e-7` stays `1e-7`)."""

    text: str


def json_of(text: str) -> object:
    """Return the JSON of a reply body, or None when it is not JSON. No reply shape accepts None."""
    try:
        return cast("object", json.loads(text, parse_float=JsonNumber))
    except (ValueError, RecursionError):
        return None


def get_json(client: Client, path: str, refusal: Refusal | None = None) -> object:
    """Return the JSON of a 2xx reply. A 404 raises not_found."""
    reply = get(client, path, refusal)
    if reply.status == NOT_FOUND_STATUS:
        msg = f"{client.fn}: HTTP 404"
        raise BrasilInterfaceApiError(ApiErrorKind.NOT_FOUND, client.fn, msg, rule="C-ERR-2")
    return json_of(reply.text)


def record_or_none[T](
    client: Client,
    path: str,
    read: Callable[[str, dict[str, object]], T],
    refusal: Refusal | None = None,
) -> T | None:
    """Return the record of a 2xx reply, or None for a 404 reply (C-NULL-1)."""
    reply = get(client, path, refusal)
    if reply.status == NOT_FOUND_STATUS:
        return None
    return read(client.fn, object_of(client.fn, json_of(reply.text)))


def mismatch(fn: str) -> BrasilInterfaceApiError:
    """Return the error for a reply body outside the shape the rules give."""
    msg = f"{fn}: the reply has an unknown shape"
    return BrasilInterfaceApiError(ApiErrorKind.UPSTREAM, fn, msg, rule="C-ERR-2")


def object_of(fn: str, value: object) -> dict[str, object]:
    """Return a JSON object of a reply, or raise upstream."""
    if not isinstance(value, dict):
        raise mismatch(fn)
    return cast("dict[str, object]", value)


def items_of(fn: str, value: object) -> list[object]:
    """Return the items of a JSON list of a reply, or raise upstream."""
    if not isinstance(value, list):
        raise mismatch(fn)
    return cast("list[object]", value)


def field_of(fn: str, raw: dict[str, object], name: str) -> object:
    """Return a field of a reply object. A field the reply does not send is upstream."""
    if name not in raw:
        raise mismatch(fn)
    return raw[name]


def text_field(fn: str, raw: dict[str, object], name: str) -> str:
    """Return a text field of a reply object, or raise upstream."""
    value = field_of(fn, raw, name)
    if not isinstance(value, str):
        raise mismatch(fn)
    return value


def digits_field(fn: str, raw: dict[str, object], name: str, count: int, drop: str = "") -> str:
    """Return the field as `count` digits once `drop` is removed, else upstream (brasilApi.R12)."""
    value = text_field(fn, raw, name).replace(drop, "")
    if re.fullmatch(rf"[0-9]{{{count}}}", value) is None:
        raise mismatch(fn)
    return value


def text_or_null(fn: str, raw: dict[str, object], name: str) -> str | None:
    """Return a text field of a reply object, or None when the reply sends null."""
    return None if field_of(fn, raw, name) is None else text_field(fn, raw, name)


def int_or_null(fn: str, raw: dict[str, object], name: str) -> int | None:
    """Return an integer field of a reply object, or None when the reply sends null."""
    value = field_of(fn, raw, name)
    if value is None:
        return None
    if type(value) is not int:
        raise mismatch(fn)
    return value


def texts_field(fn: str, raw: dict[str, object], name: str) -> tuple[str, ...]:
    """Return a list of text in a field of a reply object, or raise upstream."""
    items = items_of(fn, field_of(fn, raw, name))
    if not all(isinstance(item, str) for item in items):
        raise mismatch(fn)
    return tuple(cast("list[str]", items))
