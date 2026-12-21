# Copyright 2023-2026 Pietro Bondioli
"""Types the fixtures and the tests share: one scripted reply, and what the server saw."""

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class Answer:
    """One scripted reply: status, headers, body, and how long to wait before sending it."""

    status: int = 200
    body: str = ""
    headers: dict[str, str] = field(default_factory=dict[str, str])
    delay: float = 0.0


@dataclass(slots=True)
class Recorder:
    """What the server saw: the path and the User-Agent of each request, in order."""

    requests: list[tuple[str, str]] = field(default_factory=list[tuple[str, str]])
