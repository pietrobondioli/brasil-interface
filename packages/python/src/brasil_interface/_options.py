# Copyright 2023-2026 Pietro Bondioli
"""Option values shared by the domains (C-MODE-1, C-OPT-2). None means not given."""

from collections.abc import Sequence
from typing import Literal

from brasil_interface.errors import bad_argument

type Mode = Literal["permissive", "strict"]
_MODES: tuple[Mode, ...] = ("permissive", "strict")


def check_bool(fn: str, name: str, flag: object, *, default: bool = False) -> bool:
    """Return the flag, or raise invalid_argument unless it is a bool (C-OPT-2)."""
    if flag is None:
        return default
    if isinstance(flag, bool):
        return flag
    raise bad_argument(fn, name, "C-OPT-2", f"{name} must be true or false")


def check_choice[T: str](fn: str, name: str, value: object, choices: Sequence[T]) -> T:
    """Return the choice `value` names, the first when None, or raise invalid_argument (C-OPT-2)."""
    if value is None:
        return choices[0]
    for choice in choices:
        if value == choice:
            return choice
    known = " or ".join(f'"{choice}"' for choice in choices)
    raise bad_argument(fn, name, "C-OPT-2", f"{name} must be {known}")


def check_mode(fn: str, mode: object) -> Mode:
    """Return the mode, or raise invalid_argument for any other value."""
    return check_choice(fn, "mode", mode, _MODES)
