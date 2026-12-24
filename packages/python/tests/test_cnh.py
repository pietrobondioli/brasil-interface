# Copyright 2023-2026 Pietro Bondioli
"""CNH (cnh.R1 to cnh.R11)."""

from collections.abc import Callable

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, cnh


def test_known_vector_is_valid() -> None:
    """A made-up vector with the residues of the compilation's gold vector passes (cnh.R4, R5)."""
    assert cnh.is_valid("52361898337")


def test_all_same_is_invalid() -> None:
    """Eleven equal digits are invalid even when the check digits match (R6)."""
    assert not cnh.is_valid("00000000000")


def test_generate_is_valid() -> None:
    """Generated numbers pass isValid."""
    assert all(cnh.is_valid(cnh.generate()) for _ in range(50))


def test_no_format_function() -> None:
    """The CNH module has no format function: no sourced mask (DEC-43)."""
    assert not hasattr(cnh, "format")
    with pytest.raises(BrasilInterfaceError) as ctx:
        cnh.parse("1234")
    assert ctx.value.kind == ErrorKind.INVALID_INPUT


def test_generate_retries_an_all_same_draw(draws: Callable[[str], None]) -> None:
    """Nine zeros give 00000000000, which R6 rejects; the next draw gives 52361898337."""
    draws("0" * 9 + "523618983")
    assert cnh.generate() == "52361898337"
