# Copyright 2023-2026 Pietro Bondioli
"""CNPJ, numeric and alphanumeric (cnpj.R1 to cnpj.R12)."""

import pytest

from brasil_interface import cnpj
from brasil_interface.errors import BrasilInterfaceError, ErrorKind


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


def test_get_info_splits_root_branch_and_check_digits() -> None:
    """Positions 1-8, 9-12 and 13-14; letters stay in the root and the branch (cnpj.R12)."""
    assert cnpj.get_info("12.ABC.345/01DE-35") == cnpj.CnpjInfo(
        root="12ABC345",
        branch="01DE",
        check_digits="35",
    )
    assert cnpj.get_info("18256702000104") == cnpj.CnpjInfo(
        root="18256702",
        branch="0001",
        check_digits="81",
    )


def test_get_info_names_r5_for_a_wrong_first_check_digit() -> None:
    """DV1 wrong (position 13) is invalid_check_digit with cnpj.R5."""
    with pytest.raises(BrasilInterfaceError) as caught:
        cnpj.get_info("12ABC34501DE25")
    assert caught.value.kind is ErrorKind.INVALID_CHECK_DIGIT
    assert caught.value.function == "cnpj.getInfo"
    assert caught.value.rule == "cnpj.R5"


def test_get_info_names_r6_for_a_wrong_second_check_digit() -> None:
    """DV2 wrong (position 14) is invalid_check_digit with cnpj.R6, after DV1 passes."""
    with pytest.raises(BrasilInterfaceError) as caught:
        cnpj.get_info("12ABC34501DE36")
    assert caught.value.kind is ErrorKind.INVALID_CHECK_DIGIT
    assert caught.value.rule == "cnpj.R6"


@pytest.mark.parametrize("value", ["12ABC34501DE3", "", "12ABC34501DE35X", "12ABC34501DE3A"])
def test_get_info_shape_error_is_invalid_input_before_any_check(value: str) -> None:
    """The shape is checked first: a wrong length or character is invalid_input (cnpj.R1)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        cnpj.get_info(value)
    assert caught.value.kind is ErrorKind.INVALID_INPUT
    assert caught.value.function == "cnpj.getInfo"
    assert caught.value.rule == "cnpj.R1"
