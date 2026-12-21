# Copyright 2023-2026 Pietro Bondioli
"""Shared fixtures."""

import secrets
from collections.abc import Callable, Sequence

import pytest


@pytest.fixture
def draws(monkeypatch: pytest.MonkeyPatch) -> Callable[[str], None]:
    """Make `secrets.choice` return the characters of a string, in order."""

    def script(chars: str) -> None:
        feed = iter(chars)

        def choice(_alphabet: Sequence[str]) -> str:
            return next(feed)

        monkeypatch.setattr(secrets, "choice", choice)

    return script
