# Copyright 2023-2026 Pietro Bondioli
"""Arguments: trimming, UF and IBGE code, and the field each error names (C-NORM-2, C-NORM-9)."""

import pytest

from brasil_interface_apis._text import UFS, code_of, trim, uf_of
from brasil_interface_apis.errors import ApiErrorKind, BrasilInterfaceApiError


def test_trim_takes_only_white_space_off_the_ends() -> None:
    """C-NORM-2 is Unicode White_Space: the control characters U+001C to U+001F stay."""
    assert trim(" \u3000\x1cSP\x1f \t") == "\x1cSP\x1f"
    assert trim(None) == ""


@pytest.mark.parametrize("uf", sorted(UFS))
def test_each_of_the_27_ufs_is_canonical_in_any_case(uf: str) -> None:
    """Every one of the 27 codes is accepted, folded to upper case."""
    assert uf_of("fn", uf.lower()) == uf


def test_a_bad_uf_is_invalid_argument_naming_uf_and_its_rule() -> None:
    """A code outside the 27 is refused, naming the uf field, its function and rule C-NORM-9."""
    with pytest.raises(BrasilInterfaceApiError) as caught:
        uf_of("fn", "XX")
    error = caught.value
    assert (error.kind, error.function, error.field, error.rule) == (
        ApiErrorKind.INVALID_ARGUMENT,
        "fn",
        "uf",
        "C-NORM-9",
    )


def test_a_bad_code_is_invalid_argument_naming_code_and_its_rule() -> None:
    """A code that is not seven digits is refused, naming the code field, function and rule."""
    with pytest.raises(BrasilInterfaceApiError) as caught:
        code_of("fn", "12")
    error = caught.value
    assert (error.kind, error.function, error.field, error.rule) == (
        ApiErrorKind.INVALID_ARGUMENT,
        "fn",
        "code",
        "ibge.R2",
    )
