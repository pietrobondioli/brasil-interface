# Copyright 2023-2026 Pietro Bondioli
"""Option values shared by the domains (C-MODE-1, C-OPT-2)."""

from typing import Literal

from brasil_interface.errors import bad_argument

type Mode = Literal["permissive", "strict"]


def check_bool(fn: str, name: str, flag: object) -> bool:
    """Return the flag, or raise invalid_argument unless it is a bool (C-OPT-2)."""
    if isinstance(flag, bool):
        return flag
    raise bad_argument(fn, name, "C-OPT-2", f"{name} must be true or false")


def check_mode(fn: str, mode: object) -> Mode:
    """Return the mode, or raise invalid_argument for any other value."""
    if mode == "permissive":
        return "permissive"
    if mode == "strict":
        return "strict"
    raise bad_argument(fn, "mode", "C-OPT-2", 'mode must be "permissive" or "strict"')
