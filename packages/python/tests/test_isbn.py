# Copyright 2023-2026 Pietro Bondioli
"""ISBN-13 (isbn.R1 to isbn.R8)."""

from collections.abc import Callable
from typing import cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, isbn

WIDE_DIGITS = "\uff19\uff17\uff18\uff10\uff13\uff10\uff16\uff14\uff10\uff16\uff11\uff15\uff17"


def test_accepts_an_isbn_13_with_prefix_978_or_979_and_the_check_digit_right() -> None:
    """A 13-digit ISBN with a GS1 prefix passes when its check digit is right (R1 to R5)."""
    assert isbn.is_valid("978-92-95055-12-4")
    assert isbn.is_valid("9780306406157")
    assert isbn.is_valid("9791032305690")
    assert isbn.is_valid("9780000000040")


def test_rejects_a_wrong_check_digit() -> None:
    """A check digit that does not match the first 12 digits fails (R4)."""
    assert not isbn.is_valid("9780306406158")
    assert not isbn.is_valid("9780000000041")


def test_accepts_prefix_979_and_rejects_any_other_prefix() -> None:
    """Only 978 and 979 are GS1 prefixes (R3); the check digit alone is not enough."""
    assert isbn.is_valid("9791032305690")
    assert not isbn.is_valid("9770306406157")
    assert not isbn.is_valid("1234567890123")


def test_rejects_isbn_10_and_any_length_other_than_13() -> None:
    """ISBN-10 is out (DEC-115), and only 13 digits pass (R1)."""
    assert not isbn.is_valid("0306406152")
    assert not isbn.is_valid("030640615X")
    assert not isbn.is_valid("978030640615")
    assert not isbn.is_valid("97803064061577")


def test_removes_hyphens_and_spaces_anywhere_and_rejects_other_characters() -> None:
    """Hyphens and spaces go; dots and non-ASCII digits do not (R2, C-NORM-3, C-NORM-4)."""
    assert isbn.is_valid("978-0-306-40615-7")
    assert isbn.is_valid("978 0306406157")
    assert isbn.is_valid("9780306406157 ")
    assert not isbn.is_valid("978.0306406157")
    assert not isbn.is_valid(WIDE_DIGITS)


def test_rejects_an_empty_string_and_a_value_over_the_cap() -> None:
    """Blank and empty values are false, and so is one over 256 code points (C-NORM-7, C-NORM-8)."""
    assert not isbn.is_valid("")
    assert not isbn.is_valid("   ")
    assert not isbn.is_valid("9" * 257)


def test_is_valid_gives_false_for_a_value_that_is_not_a_string() -> None:
    """A non-string is not a value: the predicate answers false (C-NORM-1)."""
    assert not isbn.is_valid(cast("str", 9_780_306_406_157))
    assert not isbn.is_valid(cast("str", None))


def test_format_and_parse_give_the_13_digits_with_no_hyphens_and_no_check() -> None:
    """Format and parse give the 13 digits, check the prefix (R3) and not the check digit."""
    assert isbn.format("978-92-95055-12-4") == "9789295055124"
    assert isbn.format("978-0-306-40615-7") == "9780306406157"
    assert isbn.format("9780306406158") == "9780306406158"
    assert isbn.parse("978 92 95055 12 4") == "9789295055124"
    assert isbn.parse("978-92-95055-12-4") == "9789295055124"


def test_get_info_gives_the_canonical_form_prefix_and_check_digit() -> None:
    """get_info returns the 13 digits, the 3-digit prefix and the check digit as text (R8)."""
    assert isbn.get_info("9780306406157") == isbn.IsbnInfo(
        canonical="9780306406157",
        prefix="978",
        check_digit="7",
    )
    assert isbn.get_info("9791032305690") == isbn.IsbnInfo(
        canonical="9791032305690",
        prefix="979",
        check_digit="0",
    )
    assert isbn.get_info("978-92-95055-12-4") == isbn.IsbnInfo(
        canonical="9789295055124",
        prefix="978",
        check_digit="4",
    )


def test_get_info_gives_check_digit_zero_when_the_weighted_sum_is_a_multiple_of_ten() -> None:
    """The check is (10 - S mod 10) mod 10, so a zero sum gives 0 (R4)."""
    assert isbn.get_info("9780000000040").check_digit == "0"


WRONG_CALLS: list[tuple[Callable[[object], object], object, ErrorKind, str]] = [
    (lambda v: isbn.format(cast("str", v)), "0306406152", ErrorKind.INVALID_INPUT, "isbn.R1"),
    (lambda v: isbn.parse(cast("str", v)), "030640615X", ErrorKind.INVALID_INPUT, "isbn.R2"),
    (lambda v: isbn.format(cast("str", v)), "97803064061X7", ErrorKind.INVALID_INPUT, "isbn.R2"),
    (lambda v: isbn.format(cast("str", v)), "9770306406157", ErrorKind.INVALID_INPUT, "isbn.R3"),
    (lambda v: isbn.parse(cast("str", v)), "9770306406157", ErrorKind.INVALID_INPUT, "isbn.R3"),
    (lambda v: isbn.format(cast("str", v)), "", ErrorKind.INVALID_INPUT, "isbn.R1"),
    (lambda v: isbn.get_info(cast("str", v)), "", ErrorKind.INVALID_INPUT, "isbn.R1"),
    (
        lambda v: isbn.get_info(cast("str", v)),
        "9770306406157",
        ErrorKind.INVALID_INPUT,
        "isbn.R3",
    ),
    (
        lambda v: isbn.get_info(cast("str", v)),
        "9780306406158",
        ErrorKind.INVALID_CHECK_DIGIT,
        "isbn.R4",
    ),
]


@pytest.mark.parametrize(("call", "value", "kind", "rule"), WRONG_CALLS)
def test_wrong_input_raises_the_kind_and_the_rule(
    call: Callable[[object], object],
    value: object,
    kind: ErrorKind,
    rule: str,
) -> None:
    """A wrong shape or prefix is invalid_input; a wrong check digit is invalid_check_digit."""
    with pytest.raises(BrasilInterfaceError) as caught:
        call(value)
    assert caught.value.kind == kind
    assert caught.value.rule == rule
