# Copyright 2023-2026 Pietro Bondioli
"""The clients' HTTP: GET with C-NET-3 retries, the C-NET-2 timeout, no redirects (C-NET-6)."""

import contextlib
import email.utils
import http.client
import json
import math
import re
import socket
import threading
import time
import urllib.parse
from dataclasses import dataclass
from typing import Final, cast

from brasil_interface_apis.errors import ApiErrorKind, BrasilInterfaceApiError

VERSION: Final = "0.1.0"
DEFAULT_TIMEOUT: Final = 10
# Longer timeouts fail in the threading and socket layers. A limit this long never fires anyway.
MAX_TIMEOUT: Final = 1e8
WAITS: Final = (1, 2)  # seconds before the first and the second retry (C-NET-3)
RETRY_STATUS: Final = (502, 503, 504)
SUCCESS: Final = range(200, 300)
NOT_FOUND_STATUS: Final = 404
RATE_LIMIT_STATUS: Final = 429
# Printable ASCII and not only spaces: a line break would start another header (C-NET-2).
USER_AGENT: Final = re.compile(r" *[!-~][ -~]*")
URL_CHARACTERS: Final = re.compile(r"[!-~]+")
SECONDS: Final = re.compile(r"[0-9]{1,18}")  # longer counts are no wait at all
HTTP_DATE: Final = re.compile(
    r"[A-Z][a-z]{2}, [0-9]{2} [A-Z][a-z]{2} [0-9]{4} [0-9]{2}:[0-9]{2}:[0-9]{2} GMT",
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


def _option(fn: str, name: str, value: object, default: str) -> str:
    """Return a text option, or the default when absent. Any other type is invalid_argument."""
    if value is None:
        return default
    if not isinstance(value, str):
        msg = f"{fn}: {name} must be a string"
        raise BrasilInterfaceApiError(ApiErrorKind.INVALID_ARGUMENT, fn, msg)
    return value


def _absolute_http(url: str) -> bool:
    """Return whether a URL is absolute http or https, with a host and a valid port (C-NET-2)."""
    if URL_CHARACTERS.fullmatch(url) is None:
        return False
    try:
        parts = urllib.parse.urlsplit(url)
        port = parts.port  # ValueError for a port that is no number, or is above 65535
    except ValueError:
        return False
    return parts.scheme in ("http", "https") and bool(parts.hostname) and port != 0


def client_of(
    fn: str,
    default_url: str,
    base_url: str | None,
    timeout: float,
    user_agent: str | None,
) -> Client:
    """Return the client for a call, or raise invalid_argument for a bad option (C-NET-2)."""
    url = _option(fn, "base_url", base_url, default_url)
    agent = _option(fn, "user_agent", user_agent, f"brasil-interface/{VERSION}")
    if type(timeout) not in (int, float) or not 0 < timeout < math.inf:
        msg = f"{fn}: timeout must be a number of seconds above 0"
        raise BrasilInterfaceApiError(ApiErrorKind.INVALID_ARGUMENT, fn, msg)
    if not _absolute_http(url):
        msg = f"{fn}: base_url must be an absolute http or https URL with a host"
        raise BrasilInterfaceApiError(ApiErrorKind.INVALID_ARGUMENT, fn, msg)
    if USER_AGENT.fullmatch(agent) is None:
        msg = f"{fn}: user_agent must be printable ASCII"
        raise BrasilInterfaceApiError(ApiErrorKind.INVALID_ARGUMENT, fn, msg)
    return Client(fn, url.removesuffix("/"), min(float(timeout), MAX_TIMEOUT), agent)


def retry_after(header: str | None) -> int | None:
    """Return the seconds a Retry-After header asks for, or None if it is in neither form."""
    value = header or ""
    if SECONDS.fullmatch(value) is not None:
        return int(value)
    if HTTP_DATE.fullmatch(value) is None:
        return None
    try:
        when = email.utils.parsedate_to_datetime(value)
    except ValueError:
        return None
    return max(0, round(when.timestamp() - time.time()))


def connection_for(url: urllib.parse.SplitResult, timeout: float) -> http.client.HTTPConnection:
    """Return a connection to the URL's host, over https or else http. client_of checked the URL."""
    host = url.hostname or ""
    if url.scheme == "https":
        return http.client.HTTPSConnection(host, url.port, timeout=timeout)
    return http.client.HTTPConnection(host, url.port, timeout=timeout)


def _interrupt(sock: socket.socket) -> None:
    """Cut the socket short when the deadline passes, so a read in progress returns."""
    with contextlib.suppress(OSError):
        sock.shutdown(socket.SHUT_RDWR)


def _send(client: Client, path: str) -> Reply:
    """One request, with no retry. Any status comes back as a Reply."""
    deadline = time.monotonic() + client.timeout
    connection: http.client.HTTPConnection | None = None
    timer: threading.Timer | None = None
    try:
        url = urllib.parse.urlsplit(client.base_url + path)
        connection = connection_for(url, client.timeout)
        connection.connect()
        sock = cast("socket.socket", connection.sock)
        timer = threading.Timer(max(0.0, deadline - time.monotonic()), _interrupt, (sock,))
        timer.daemon = True
        timer.start()
        target = url.path + (f"?{url.query}" if url.query else "")
        headers = {"accept": "application/json", "user-agent": client.user_agent}
        connection.request("GET", target, headers=headers)
        response = connection.getresponse()
        seconds = retry_after(response.getheader("retry-after"))
        body = response.read()
        return Reply(response.status, body.decode("utf-8", errors="replace"), seconds)
    except (OSError, http.client.HTTPException, ValueError) as error:
        kind = ApiErrorKind.TIMEOUT if time.monotonic() >= deadline else ApiErrorKind.NETWORK
        raise BrasilInterfaceApiError(kind, client.fn, f"{client.fn}: {kind}") from error
    finally:
        if timer is not None:
            timer.cancel()
        if connection is not None:
            connection.close()


def get(client: Client, path: str, attempt: int = 0) -> Reply:
    """GET with the C-NET-3 retries. Gives a 2xx or 404 reply, and raises for anything else."""
    try:
        reply = _send(client, path)
    except BrasilInterfaceApiError as error:  # network or timeout, always retried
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
                retry_after=reply.retry_after,
            )
        failure = BrasilInterfaceApiError(
            ApiErrorKind.UPSTREAM,
            client.fn,
            f"{client.fn}: HTTP {reply.status}",
        )
        if reply.status not in RETRY_STATUS:
            raise failure
    if attempt == len(WAITS):
        raise failure
    time.sleep(WAITS[attempt])
    return get(client, path, attempt + 1)


def json_of(text: str) -> object:
    """Return the JSON of a reply body, or None when it is not JSON. No reply shape accepts None."""
    try:
        return cast("object", json.loads(text))
    except (ValueError, RecursionError):
        return None


def get_json(client: Client, path: str) -> object:
    """Return the JSON of a 2xx reply. A 404 raises not_found."""
    reply = get(client, path)
    if reply.status == NOT_FOUND_STATUS:
        msg = f"{client.fn}: HTTP 404"
        raise BrasilInterfaceApiError(ApiErrorKind.NOT_FOUND, client.fn, msg)
    return json_of(reply.text)


def mismatch(fn: str) -> BrasilInterfaceApiError:
    """Return the error for a reply body outside the shape the rules give."""
    msg = f"{fn}: the reply has an unknown shape"
    return BrasilInterfaceApiError(ApiErrorKind.UPSTREAM, fn, msg)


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
