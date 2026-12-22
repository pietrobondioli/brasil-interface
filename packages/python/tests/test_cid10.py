# Copyright 2023-2026 Pietro Bondioli
"""CID-10 (cid10.R1 to cid10.R6)."""

from collections.abc import Callable
from typing import cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, cid10


def test_accepts_a_subcategory_with_or_without_the_dot_in_any_case() -> None:
    """A 4-character code passes with the dot or without, in any case (R1, R3)."""
    assert cid10.is_valid("A00.0")
    assert cid10.is_valid("A000")
    assert cid10.is_valid(" a00.0 ")
    assert cid10.is_valid("U80.1")


def test_accepts_a_category_with_no_subdivision_and_rejects_one_with_subdivisions() -> None:
    """A 3-character code is valid only when it is a category with no subdivision (R3)."""
    assert cid10.is_valid("A09")
    assert cid10.is_valid("B99")
    assert not cid10.is_valid("A00")
    assert not cid10.is_valid("U80")


def test_rejects_a_code_not_in_the_list_or_of_the_wrong_shape() -> None:
    """Not in the list, wrong length, a letter O for a zero, or over the cap is false."""
    assert not cid10.is_valid("A.00")
    assert not cid10.is_valid("A0000")
    assert not cid10.is_valid("1A00")
    assert not cid10.is_valid("A0O.0")
    assert not cid10.is_valid("\uff21" + "00.0")
    assert not cid10.is_valid("")
    assert not cid10.is_valid("A" + "0" * 256)


def test_is_valid_gives_false_for_a_value_that_is_not_a_string() -> None:
    """A non-string is not a value: the predicate answers false (C-NORM-1)."""
    assert not cid10.is_valid(cast("str", 1))


def test_format_gives_aaa_d_for_4_characters_and_aaa_for_3() -> None:
    """Format inserts the dot only for 4 characters (R4)."""
    assert cid10.format("A00.0") == "A00.0"
    assert cid10.format("a000") == "A00.0"
    assert cid10.format("A.09") == "A09"
    assert cid10.format("A00") == "A00"


def test_parse_gives_the_canonical_form_with_no_dot() -> None:
    """Parse returns AAA or AAAD, upper case, with no dot (R4)."""
    assert cid10.parse("A00.0") == "A000"
    assert cid10.parse(" U80.1 ") == "U801"
    assert cid10.parse("a09") == "A09"
    assert cid10.parse("A00") == "A00"


WRONG_SHAPE: list[tuple[Callable[[object], str], object, str]] = [
    (lambda v: cid10.format(cast("str", v)), "A0000", "cid10.R1"),
    (lambda v: cid10.parse(cast("str", v)), "A0O.0", "cid10.R1"),
    (lambda v: cid10.format(cast("str", v)), "A!00", "cid10.R2"),
    (lambda v: cid10.parse(cast("str", v)), 1, "cid10.R1"),
]


@pytest.mark.parametrize(("call", "value", "rule"), WRONG_SHAPE)
def test_wrong_shape_raises_invalid_input_naming_the_rule(
    call: Callable[[object], str],
    value: object,
    rule: str,
) -> None:
    """A wrong shape gives invalid_input and the rule of the first step it breaks (C-ERR-3)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        call(value)
    assert caught.value.kind == ErrorKind.INVALID_INPUT
    assert caught.value.rule == rule


def test_get_returns_the_record_with_empty_flags_as_none() -> None:
    """A row of the list, with the three flags None when the source leaves them empty (C-NULL-2)."""
    record = cid10.get("A00.0")
    assert record == cid10.Cid10Info(
        code="A000",
        description="Cólera devida a Vibrio cholerae 01, biótipo cholerae",
        classif=None,
        restr_sexo=None,
        causa_obito=None,
    )
    assert cid10.get("Z99.9") is not None


def test_get_returns_the_flags_the_source_gives() -> None:
    """CLASSIF, RESTRSEXO and CAUSAOBITO come through as the source has them."""
    d630 = cid10.get("D630")
    assert d630 is not None
    assert (d630.classif, d630.restr_sexo, d630.causa_obito) == ("*", None, None)
    a065 = cid10.get("A065")
    assert a065 is not None
    assert (a065.classif, a065.restr_sexo, a065.causa_obito) == ("+", None, None)
    a34 = cid10.get("A34")
    assert a34 is not None
    assert (a34.classif, a34.restr_sexo, a34.causa_obito) == (None, "F", None)
    b260 = cid10.get("B260")
    assert b260 is not None
    assert (b260.classif, b260.restr_sexo, b260.causa_obito) == ("+", "M", None)
    a311 = cid10.get("A311")
    assert a311 is not None
    assert (a311.classif, a311.restr_sexo, a311.causa_obito) == (None, None, "N")


@pytest.mark.parametrize("value", ["A00", "", "1A00", 1])
def test_get_returns_none_for_an_absent_malformed_or_non_text_key(value: object) -> None:
    """A key that is absent, malformed or not text gives None (C-NULL-1)."""
    assert cid10.get(cast("str", value)) is None
