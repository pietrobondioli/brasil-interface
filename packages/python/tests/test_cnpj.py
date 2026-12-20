# Copyright 2023-2026 Pietro Bondioli
"""CNPJ, numeric and alphanumeric (cnpj.R1 to cnpj.R11)."""

from brasil_interface import cnpj


def test_alphanumeric_value_is_valid_after_upper_folding() -> None:
    """Lower-case letters fold to upper case before the check (C-NORM-5)."""
    assert cnpj.is_valid("12.abc.345/01de-35")
    assert cnpj.parse("12.abc.345/01de-35") == "12ABC34501DE35"


def test_format_mask() -> None:
    """The mask is `dd.ddd.ddd/dddd-dd`."""
    assert cnpj.format("12ABC34501DE35") == "12.ABC.345/01DE-35"


def test_generate_is_valid_and_alphanumeric() -> None:
    """Generated values pass isValid; positions 1-12 may hold letters (DEC-44)."""
    values = [cnpj.generate() for _ in range(50)]
    assert all(cnpj.is_valid(v) for v in values)
    assert any(c.isalpha() for v in values for c in v)
