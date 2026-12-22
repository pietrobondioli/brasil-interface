# Copyright 2023-2026 Pietro Bondioli
"""RG (rg.R1 to rg.R10)."""

import re
from collections.abc import Callable
from typing import cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, rg


def test_is_valid_sp_checks_the_check_character() -> None:
    """SP: nine characters, eight digits and a check digit or X, with the check right (R2, R3)."""
    assert rg.is_valid("12.030.001-1", "SP")
    assert rg.is_valid("120300011", "SP")
    assert rg.is_valid(" 12.030.001-1 ", "SP")
    assert rg.is_valid("24.598.981-x", "SP")
    assert rg.is_valid("24.598.981-X", "SP")
    assert rg.is_valid("24.598.973-0", "SP")
    assert rg.is_valid("11.111.111-0", "SP")
    assert rg.is_valid("12.345.678-2", "SP")
    assert not rg.is_valid("24.598.981-1", "SP")
    assert not rg.is_valid("24.598.98X-1", "SP")
    assert not rg.is_valid("12.030.001", "SP")


def test_is_valid_rj_checks_the_check_digit() -> None:
    """RJ: eight digits, with the last one right (R4, R5)."""
    assert rg.is_valid("2.799.811-1", "RJ")
    assert rg.is_valid("27998111", "RJ")
    assert rg.is_valid("1.234.567-4", "RJ")
    assert not rg.is_valid("2.799.811-2", "RJ")
    assert not rg.is_valid("2.799.81-1", "RJ")


def test_is_valid_mg_takes_an_optional_m_then_the_check_digit() -> None:
    """MG: an optional M, then eight digits with the last one right (R6, R7)."""
    assert rg.is_valid("M27998111", "MG")
    assert rg.is_valid("m27998111", "MG")
    assert rg.is_valid("27998111", "MG")
    assert not rg.is_valid("M2799811", "MG")
    assert not rg.is_valid("M27998112", "MG")


def test_is_valid_does_not_take_a_slash_as_a_separator() -> None:
    """For an RG only `.`, `-` and space are separators, so a slash breaks the value (rg.R1)."""
    assert not rg.is_valid("12/030/001-1", "SP")


def test_is_valid_other_uf_is_checked_for_shape_only() -> None:
    """Other UFs: letters and digits only, with no length rule and no check digit (R8)."""
    assert rg.is_valid("1234567890", "RS", check_digit=False)
    assert rg.is_valid("ab-12 cd", "RS", check_digit=False)
    assert not rg.is_valid("", "RS", check_digit=False)
    assert not rg.is_valid("ab/12", "RS", check_digit=False)
    assert not rg.is_valid("\u00e7a12", "RS", check_digit=False)


def test_is_valid_with_check_digit_raises_unsupported_for_other_uf() -> None:
    """The default check digit has no rule for other UFs, whatever the value (rg.R9)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        rg.is_valid("1234567890", "RS")
    assert caught.value.kind == ErrorKind.UNSUPPORTED
    assert caught.value.function == "rg.isValid"
    assert caught.value.rule == "rg.R9"


def test_is_valid_without_check_digit_checks_only_the_shape() -> None:
    """With check_digit false, SP, RJ and MG are checked for shape only (R2, R4, R6)."""
    assert rg.is_valid("12.030.001-2", "SP", check_digit=False)
    assert rg.is_valid("2.799.811-2", "RJ", check_digit=False)
    assert rg.is_valid("M27998112", "MG", check_digit=False)
    assert not rg.is_valid("2.799.811", "RJ", check_digit=False)


def test_is_valid_rejects_a_check_digit_that_is_not_a_bool() -> None:
    """A non-bool checkDigit is invalid_argument naming rg.R9 (C-OPT-2)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        rg.is_valid("12.030.001-1", "SP", check_digit=cast("bool", "yes"))
    assert caught.value.kind == ErrorKind.INVALID_ARGUMENT
    assert caught.value.field == "checkDigit"
    assert caught.value.rule == "rg.R9"


def test_is_valid_checks_the_options_before_the_uf() -> None:
    """Options are checked first, so a bad checkDigit wins over a bad UF (C-SIG-12)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        rg.is_valid("x", "XX", check_digit=cast("bool", "yes"))
    assert caught.value.rule == "rg.R9"


@pytest.mark.parametrize("uf", ["XX", "", "S", cast("str", None), cast("str", 1)])
def test_is_valid_rejects_an_unknown_uf(uf: str) -> None:
    """An unknown or non-string UF is invalid_argument, field uf, rule rg.R1 (C-NORM-9)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        rg.is_valid("12.030.001-1", uf)
    assert caught.value.kind == ErrorKind.INVALID_ARGUMENT
    assert caught.value.field == "uf"
    assert caught.value.rule == "rg.R1"


def test_is_valid_folds_the_uf() -> None:
    """The UF is trimmed and folded, so ` sp ` is SP (C-NORM-9)."""
    assert rg.is_valid("12.030.001-1", " sp ")


def test_is_valid_never_raises_for_a_value_that_is_not_text() -> None:
    """A non-string is not a value: the predicate answers false (C-NORM-1)."""
    assert not rg.is_valid(cast("str", None), "SP")
    assert not rg.is_valid(cast("str", 2799811), "RJ")


def test_is_valid_is_false_over_the_length_cap() -> None:
    """A raw value over 256 code points is false, even with a valid RG inside (C-NORM-8)."""
    assert not rg.is_valid("12.030.001-1" + " " * 250, "SP")


def test_format_applies_the_mask_of_the_uf() -> None:
    """SP and RJ are masked, MG and other UFs show the canonical form (R2, R4, R6, R8)."""
    assert rg.format("120300011", "SP") == "12.030.001-1"
    assert rg.format("24.598.981-x", "SP") == "24.598.981-X"
    assert rg.format(" 12.030.001-1 ", " sp ") == "12.030.001-1"
    assert rg.format("2799811-1", "RJ") == "2.799.811-1"
    assert rg.format("27998111", "MG") == "M27998111"
    assert rg.format("1234567890", "RS") == "1234567890"
    assert rg.format("ab-12 cd", "RS") == "AB12CD"


def test_format_does_not_check_the_check_digit() -> None:
    """Format shows a value with a wrong check digit as it is (C-SIG-2)."""
    assert rg.format("24.598.981-1", "SP") == "24.598.981-1"


@pytest.mark.parametrize(
    ("value", "uf", "rule"),
    [
        ("", "SP", "rg.R2"),
        ("24.598.98X-1", "SP", "rg.R2"),
        ("12030001", "SP", "rg.R2"),
        ("2799811", "RJ", "rg.R4"),
        ("M2799811", "MG", "rg.R6"),
        ("ab/12", "RS", "rg.R8"),
        (cast("str", None), "SP", "rg.R2"),
    ],
)
def test_format_raises_invalid_input_naming_the_rule_of_the_uf(
    value: str,
    uf: str,
    rule: str,
) -> None:
    """A bad value raises invalid_input with the rule of its UF (C-ERR-3)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        rg.format(value, uf)
    assert caught.value.kind == ErrorKind.INVALID_INPUT
    assert caught.value.function == "rg.format"
    assert caught.value.rule == rule


def test_format_checks_the_uf_before_the_value() -> None:
    """An unknown UF is invalid_argument even when the value is bad too (rg.R1)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        rg.format("", "XX")
    assert caught.value.kind == ErrorKind.INVALID_ARGUMENT
    assert caught.value.rule == "rg.R1"


def test_parse_returns_the_canonical_form() -> None:
    """Parse drops the separators, folds case and adds the M of MG (R2, R6, R8)."""
    assert rg.parse("12.030.001-1", "SP") == "120300011"
    assert rg.parse("24.598.981-x", "SP") == "24598981X"
    assert rg.parse("2.799.811-1", "RJ") == "27998111"
    assert rg.parse("27998111", "MG") == "M27998111"
    assert rg.parse("m27998111", "MG") == "M27998111"
    assert rg.parse("1234567890", "RS") == "1234567890"


@pytest.mark.parametrize(
    ("value", "uf", "rule"),
    [
        ("24.598.98X-1", "SP", "rg.R2"),
        ("2.799.811", "RJ", "rg.R4"),
        ("", "MG", "rg.R6"),
        ("ab/12", "RS", "rg.R8"),
        (cast("str", None), "RJ", "rg.R4"),
    ],
)
def test_parse_raises_invalid_input_naming_the_rule_of_the_uf(
    value: str,
    uf: str,
    rule: str,
) -> None:
    """A bad value raises invalid_input with the rule of its UF (C-ERR-3)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        rg.parse(value, uf)
    assert caught.value.kind == ErrorKind.INVALID_INPUT
    assert caught.value.function == "rg.parse"
    assert caught.value.rule == rule


def test_parse_rejects_an_unknown_uf() -> None:
    """Parse checks the UF first: invalid_argument, rule rg.R1."""
    with pytest.raises(BrasilInterfaceError) as caught:
        rg.parse("12.030.001-1", "XX")
    assert caught.value.kind == ErrorKind.INVALID_ARGUMENT
    assert caught.value.function == "rg.parse"
    assert caught.value.rule == "rg.R1"


def test_generate_without_uf_gives_a_valid_sp_rj_or_mg_value() -> None:
    """Without a UF the value is SP, RJ or MG, and it passes isValid for that UF (R10)."""
    for _ in range(60):
        value = rg.generate()
        assert any(rg.is_valid(value, uf) for uf in ("SP", "RJ", "MG"))
        assert "." not in value
        assert "-" not in value


def test_generate_with_uf_gives_a_valid_value_of_that_uf() -> None:
    """With a UF the value has that UF's shape and passes isValid (R2 to R7)."""
    for _ in range(30):
        sp = rg.generate(uf="SP")
        assert re.fullmatch(r"[0-9]{8}[0-9X]", sp)
        assert rg.is_valid(sp, "SP")
        rj = rg.generate(uf="RJ")
        assert re.fullmatch(r"[0-9]{8}", rj)
        assert rg.is_valid(rj, "RJ")
        mg = rg.generate(uf="MG")
        assert re.fullmatch(r"M[0-9]{8}", mg)
        assert rg.is_valid(mg, "MG")


def test_generate_formatted_applies_the_mask_of_the_uf() -> None:
    """Formatted SP and RJ values carry their mask; MG has none (R10)."""
    for _ in range(30):
        assert re.fullmatch(
            r"[0-9]{2}\.[0-9]{3}\.[0-9]{3}-[0-9X]",
            rg.generate(uf="SP", formatted=True),
        )
        assert re.fullmatch(
            r"[0-9]\.[0-9]{3}\.[0-9]{3}-[0-9]",
            rg.generate(uf="RJ", formatted=True),
        )
        assert re.fullmatch(r"M[0-9]{8}", rg.generate(uf="MG", formatted=True))


def test_generate_takes_the_drawn_digits(draws: Callable[[str], None]) -> None:
    """The generator uses one uniform draw per digit, in order, then the check character."""
    draws("12345678")
    assert rg.generate(uf="SP") == "123456782"
    draws("12345678")
    assert rg.generate(uf="SP", formatted=True) == "12.345.678-2"
    draws("24598981")
    assert rg.generate(uf="SP") == "24598981X"
    draws("1234567")
    assert rg.generate(uf="RJ") == "12345674"
    draws("1234567")
    assert rg.generate(uf="RJ", formatted=True) == "1.234.567-4"
    draws("1234567")
    assert rg.generate(uf="MG") == "M12345674"


def test_generate_rejects_a_uf_without_a_rule() -> None:
    """A valid UF other than SP, RJ and MG is unsupported (R10)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        rg.generate(uf="RS")
    assert caught.value.kind == ErrorKind.UNSUPPORTED
    assert caught.value.function == "rg.generate"
    assert caught.value.rule == "rg.R10"


def test_generate_rejects_an_unknown_uf() -> None:
    """An unknown or non-string UF is invalid_argument, field uf, rule rg.R1."""
    for uf in ("XX", cast("str", 1)):
        with pytest.raises(BrasilInterfaceError) as caught:
            rg.generate(uf=uf)
        assert caught.value.kind == ErrorKind.INVALID_ARGUMENT
        assert caught.value.field == "uf"
        assert caught.value.rule == "rg.R1"


def test_generate_rejects_a_formatted_that_is_not_a_bool() -> None:
    """A non-bool formatted is invalid_argument, field formatted, rule rg.R10 (C-OPT-2)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        rg.generate(formatted=cast("bool", "yes"))
    assert caught.value.kind == ErrorKind.INVALID_ARGUMENT
    assert caught.value.field == "formatted"
    assert caught.value.rule == "rg.R10"


def test_generate_checks_the_options_before_the_uf() -> None:
    """A bad formatted wins over an unsupported UF (C-SIG-12)."""
    with pytest.raises(BrasilInterfaceError) as caught:
        rg.generate(uf="RS", formatted=cast("bool", "yes"))
    assert caught.value.kind == ErrorKind.INVALID_ARGUMENT
    assert caught.value.rule == "rg.R10"
