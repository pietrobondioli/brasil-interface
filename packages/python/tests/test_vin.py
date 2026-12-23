# Copyright 2023-2026 Pietro Bondioli
"""VIN (vin.R1 to R9): mode, check digit in position 9, and the value never raises."""

from typing import Any, cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, vin


def test_unknown_mode_is_invalid_argument() -> None:
    """A mode other than permissive or strict raises invalid_argument (C-OPT-2)."""
    with pytest.raises(BrasilInterfaceError) as ctx:
        vin.is_valid("1M8GDM9AXKP042788", mode=cast("Any", "loose"))
    assert ctx.value.kind == ErrorKind.INVALID_ARGUMENT


def test_position_nine_is_checked_only_in_strict() -> None:
    """A wrong position 9 passes in permissive and fails in strict (vin.R5, R6)."""
    assert vin.is_valid("1M8GDM9A0KP042788")
    assert not vin.is_valid("1M8GDM9A0KP042788", mode="strict")


def test_check_digit_x_is_accepted_in_strict() -> None:
    """A computed remainder of 10 gives the digit X, which matches position 9 (vin.R7)."""
    assert vin.is_valid("1M8GDM9AXKP042788", mode="strict")


def test_non_text_and_over_the_cap_are_false() -> None:
    """A non-string or a value over 256 characters is not a VIN, so it is false (C-NORM-1)."""
    assert not vin.is_valid(cast("str", 1), mode="strict")
    assert not vin.is_valid("1" * 257)
