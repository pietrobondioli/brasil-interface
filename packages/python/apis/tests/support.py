# Copyright 2023-2026 Pietro Bondioli
"""Types the fixtures and the tests share: one scripted reply, and what the server saw."""

from collections.abc import Callable
from dataclasses import dataclass, field

from brasil_interface_apis.http import Client

Request = tuple[Client, str]  # the client of one request and its path, as _send gets them


@dataclass(frozen=True, slots=True)
class Answer:
    """One scripted reply: status, headers, body (text or raw bytes), and how long to wait first."""

    status: int = 200
    body: str | bytes = ""
    headers: dict[str, str] = field(default_factory=dict[str, str])
    delay: float = 0.0


@dataclass(slots=True)
class Recorder:
    """What the server saw: the path, User-Agent and Accept of each request, in order."""

    requests: list[tuple[str, str]] = field(default_factory=list[tuple[str, str]])
    accepts: list[str] = field(default_factory=list[str])


Serve = Callable[[list[Answer]], tuple[str, Recorder]]  # the serve fixture: replies in, URL out
