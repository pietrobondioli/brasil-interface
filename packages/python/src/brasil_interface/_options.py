# Copyright 2023-2026 Pietro Bondioli
"""Option values shared by the domains (C-MODE-1, C-OPT-2)."""

from typing import Literal

from brasil_interface.errors import BrasilInterfaceError, ErrorKind

type Mode = Literal["permissive", "strict"]


def check_mode(fn: str, mode: object) -> Mode:
    """Return the mode, or raise invalid_argument for any other value."""
    if mode in ("permissive", "strict"):
        return mode
    raise BrasilInterfaceError(
        ErrorKind.INVALID_ARGUMENT,
        fn,
        f'{fn}: mode must be "permissive" or "strict"',
    )
