# Copyright 2023-2026 Pietro Bondioli
"""Normalisation rules shared by every domain (C-NORM-2 to C-NORM-8)."""

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, cpf


def test_trims_unicode_white_space_but_not_feff() -> None:
    """U+3000 and U+00A0 are trimmed; U+FEFF is not."""
    assert cpf.parse("\u3000172.868.097-25\u00a0") == "17286809725"
    assert not cpf.is_valid("\ufeff17286809725")


def test_caps_length_at_256_code_points() -> None:
    """A 257-character value is rejected before any other work."""
    assert not cpf.is_valid("5" * 257)
    with pytest.raises(BrasilInterfaceError) as ctx:
        cpf.parse("5" * 257)
    assert ctx.value.kind == ErrorKind.INVALID_INPUT


def test_rejects_unicode_digits() -> None:
    """Fullwidth digits are not digits (C-NORM-4)."""
    assert not cpf.is_valid("\uff13\uff10\uff15\uff17\uff11\uff16\uff18\uff14\uff12\uff16\uff12")


def test_error_carries_spec_function_id() -> None:
    """The error names the spec id, not the Python name."""
    with pytest.raises(BrasilInterfaceError) as ctx:
        cpf.format("123")
    assert ctx.value.function == "cpf.format"
    assert ctx.value.kind == ErrorKind.INVALID_INPUT
