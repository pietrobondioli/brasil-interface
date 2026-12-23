# Copyright 2023-2026 Pietro Bondioli
"""Holidays, business days and date words (date.R1 to R22)."""

from collections.abc import Callable
from typing import cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, date
from brasil_interface.date import Holiday

# Holiday counts from the spec: national 2023 and 2024, and national and SP 2026.
NATIONAL_2023 = 9
NATIONAL_2024 = 10
SP_2026 = 11


def _error_of(call: Callable[[], object]) -> BrasilInterfaceError:
    with pytest.raises(BrasilInterfaceError) as caught:
        call()
    return caught.value


@pytest.mark.parametrize(
    "day",
    [
        "2026-01-01",
        "2026-04-21",
        "2026-05-01",
        "2026-09-07",
        "2026-10-12",
        "2026-11-02",
        "2026-11-15",
        "2026-12-25",
    ],
)
def test_fixed_national_holidays_hold_nationally_and_in_any_uf(day: str) -> None:
    """The fixed federal holidays count with no UF and with one (date.R3, R6)."""
    assert date.is_holiday(day)
    assert date.is_holiday(day, uf="SP")


def test_zumbi_day_starts_as_a_national_holiday_from_2023_12_22() -> None:
    """20/11 is a holiday only from its law's start date (date.R3, R14)."""
    assert not date.is_holiday("2023-11-20")
    assert date.is_holiday("2024-11-20")


@pytest.mark.parametrize(
    ("day", "expected"),
    [("2024-03-29", True), ("2025-04-18", True), ("2026-04-03", True), ("2026-04-05", False)],
)
def test_good_friday_is_a_national_holiday_and_easter_sunday_is_not(
    *,
    day: str,
    expected: bool,
) -> None:
    """Good Friday is Easter minus 2 days; Easter Sunday itself is not a holiday (date.R4)."""
    assert date.is_holiday(day) is expected


@pytest.mark.parametrize(
    ("good_friday", "easter"),
    [
        ("2000-04-21", "2000-04-23"),
        ("2019-04-19", "2019-04-21"),
        ("2024-03-29", "2024-03-31"),
        ("2027-03-26", "2027-03-28"),
        ("2028-04-14", "2028-04-16"),
        ("2038-04-23", "2038-04-25"),
    ],
)
def test_easter_by_the_gregorian_rule_puts_good_friday_two_days_before(
    good_friday: str,
    easter: str,
) -> None:
    """Easter Sunday is the Meeus, Jones and Butcher date, so Good Friday is two days before.

    it (date.R11).
    """
    assert date.is_holiday(good_friday)
    assert date.is_holiday(easter) is (easter[5:] == "04-21")


def test_carnival_and_corpus_christi_follow_easter_for_rio_de_janeiro() -> None:
    """Carnival is Easter minus 47 days and Corpus Christi is Easter plus 60 (date.R12, RJ rows)."""
    assert date.is_holiday("2026-02-17", uf="RJ")
    assert date.is_holiday("2026-06-04", uf="RJ")
    assert not date.is_holiday("2026-02-17")
    assert not date.is_holiday("2026-06-04")


@pytest.mark.parametrize(
    "day",
    [
        "2026-02-16",
        "2026-02-17",
        "2026-04-20",
        "2026-06-04",
        "2026-06-05",
        "2026-10-28",
        "2026-12-24",
        "2026-12-31",
    ],
)
def test_optional_points_are_not_national_holidays(day: str) -> None:
    """Carnival, the eve of Tiradentes, Corpus Christi, Public Servants Day and afternoon.

    points are not holidays (date.R5).
    """
    assert not date.is_holiday(day)


def test_state_holiday_counts_only_in_its_own_uf() -> None:
    """A UF row answers for that UF only (date.R6, R8)."""
    assert date.is_holiday("2026-07-09", uf="SP")
    assert not date.is_holiday("2026-07-09")
    assert not date.is_holiday("2026-07-09", uf="RJ")


def test_uf_option_is_trimmed_and_case_insensitive() -> None:
    """A lowercase or padded UF is the same UF (C-NORM-2)."""
    assert date.is_holiday("2026-07-09", uf=" sp ")
    assert date.is_holiday("2026-07-09", uf="sp")


@pytest.mark.parametrize(
    "day",
    ["2026-12-25", "2026-02-30"],
)
def test_held_uf_raises_unsupported_before_the_date_is_read(day: str) -> None:
    """A UF on hold raises for any date, national holidays included, and before the date is.

    read (date.R7).
    """
    error = _error_of(lambda: date.is_holiday(day, uf="ES"))
    assert error.kind == ErrorKind.UNSUPPORTED
    assert error.rule == "date.R7"


@pytest.mark.parametrize(
    ("day", "uf"),
    [("2026-12-08", "AM"), ("2026-03-19", "CE"), ("2026-03-06", "PE"), ("2026-07-08", "SE")],
)
def test_conflicted_or_held_uf_raises_unsupported(day: str, uf: str) -> None:
    """A UF with a conflict row or no settled data is on hold (date.R7, R9, R10)."""
    assert _error_of(lambda: date.is_holiday(day, uf=uf)).kind == ErrorKind.UNSUPPORTED


def test_unknown_uf_is_an_invalid_argument_naming_the_uf_option() -> None:
    """An unknown UF is an argument error on the `uf` field (C-NORM-9)."""
    error = _error_of(lambda: date.is_holiday("2026-12-25", uf="XX"))
    assert error.kind == ErrorKind.INVALID_ARGUMENT
    assert error.field == "uf"


@pytest.mark.parametrize("day", ["2026-02-30", "2026-2-3", "2026-12-25T00:00", "", None])
def test_a_value_that_is_not_an_iso_day_is_not_a_holiday(day: str) -> None:
    """is_holiday gives False for a bad date and does not raise (date.R2)."""
    assert date.is_holiday(day) is False


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        ("2026-12-22", True),
        ("2026-12-25", False),
        ("2026-12-26", False),
        ("2026-12-27", False),
        ("2026-12-28", True),
    ],
)
def test_business_day_is_monday_to_friday_and_not_a_holiday(*, day: str, expected: bool) -> None:
    """A business day is Monday to Friday and not a holiday (date.R17)."""
    assert date.is_business_day(day) is expected


def test_business_day_follows_the_uf_scope() -> None:
    """With uf, a state holiday is not a business day; without it, it is (date.R17)."""
    assert not date.is_business_day("2026-07-09", uf="SP")
    assert date.is_business_day("2026-07-09")


def test_business_day_gives_false_for_a_bad_date_and_raises_for_a_held_uf() -> None:
    """A bad date gives False; a held UF raises unsupported (C-SIG-1, date.R7)."""
    assert date.is_business_day("2026-02-30") is False
    assert date.is_business_day("2026-2-3") is False
    assert (
        _error_of(lambda: date.is_business_day("2026-12-25", uf="ES")).kind == ErrorKind.UNSUPPORTED
    )


@pytest.mark.parametrize(
    ("start", "n", "expected"),
    [
        ("2026-12-24", 1, "2026-12-28"),
        ("2026-12-26", 1, "2026-12-28"),
        ("2026-12-22", 1, "2026-12-23"),
        ("2026-12-22", 3, "2026-12-28"),
        ("2026-12-31", 1, "2027-01-04"),
        ("2026-04-02", 1, "2026-04-06"),
        ("2026-12-22", 0, "2026-12-22"),
        ("2026-12-26", 0, "2026-12-26"),
    ],
)
def test_add_business_days_skips_weekends_and_holidays(start: str, n: int, expected: str) -> None:
    """The n-th business day after the date; n = 0 returns the date unchanged (date.R18)."""
    assert date.add_business_days(start, n) == expected


@pytest.mark.parametrize(
    ("start", "n", "expected"),
    [
        ("2026-12-28", 1, "2026-12-24"),
        ("2026-12-28", 2, "2026-12-23"),
        ("2027-01-04", 1, "2026-12-31"),
        ("2026-12-22", 0, "2026-12-22"),
        ("2026-12-27", 0, "2026-12-27"),
    ],
)
def test_sub_business_days_walks_back_skipping_weekends_and_holidays(
    start: str,
    n: int,
    expected: str,
) -> None:
    """The n-th business day before the date; n = 0 returns the date unchanged (date.R19)."""
    assert date.sub_business_days(start, n) == expected


def test_walk_reaches_the_first_and_last_day_of_the_calendar_but_not_past_them() -> None:
    """The last day is reached exactly, one more day is out of range (date.R18, R19)."""
    assert date.add_business_days("9999-12-30", 1) == "9999-12-31"
    assert date.add_business_days("9999-12-31", 0) == "9999-12-31"
    assert _error_of(lambda: date.add_business_days("9999-12-31", 1)).kind == ErrorKind.OUT_OF_RANGE
    assert _error_of(lambda: date.add_business_days("9999-12-30", 2)).rule == "date.R18"
    assert date.sub_business_days("0001-01-03", 1) == "0001-01-02"
    error = _error_of(lambda: date.sub_business_days("0001-01-02", 1))
    assert error.kind == ErrorKind.OUT_OF_RANGE
    assert error.rule == "date.R19"


def test_walk_rejects_a_negative_n_and_a_bad_date_with_their_own_kinds() -> None:
    """A negative n is an argument error (R18, R19); a bad date is invalid_input (R2)."""
    error = _error_of(lambda: date.add_business_days("2026-12-24", -1))
    assert error.kind == ErrorKind.INVALID_ARGUMENT
    assert error.field == "n"
    assert error.rule == "date.R18"
    assert _error_of(lambda: date.sub_business_days("2026-12-24", -1)).rule == "date.R19"
    bad = _error_of(lambda: date.add_business_days("2026-02-30", 1))
    assert bad.kind == ErrorKind.INVALID_INPUT
    assert bad.rule == "date.R2"


def test_walk_checks_n_before_the_date_and_the_uf_before_n() -> None:
    """Order of checks: the UF, then n, then the date (C-SIG-12, C-ERR-1)."""
    assert (
        _error_of(lambda: date.add_business_days("2026-02-30", -1)).kind
        == ErrorKind.INVALID_ARGUMENT
    )
    assert (
        _error_of(lambda: date.add_business_days("2026-12-24", -1, uf="ES")).kind
        == ErrorKind.UNSUPPORTED
    )


def test_walk_rejects_an_n_that_is_not_an_int() -> None:
    """N must be a whole number (date.R18)."""
    error = _error_of(lambda: date.add_business_days("2026-12-24", cast("int", "1")))
    assert error.kind == ErrorKind.INVALID_ARGUMENT
    assert error.field == "n"


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        ("2026-12-24", "2026-12-28", 1),
        ("2026-12-22", "2026-12-22", 0),
        ("2026-12-28", "2026-12-24", -1),
        ("2026-12-22", "2026-12-28", 3),
        ("2026-12-28", "2026-12-22", -3),
    ],
)
def test_difference_counts_business_days_after_start_up_to_end(
    start: str,
    end: str,
    expected: int,
) -> None:
    """Counts the business days after start up to and including end; negative when end is.

    earlier (date.R20).
    """
    assert date.difference_in_business_days(start, end) == expected


@pytest.mark.parametrize("n", [0, 1, 2, 3, 5])
def test_difference_undoes_add_business_days(n: int) -> None:
    """Round trip: the difference from a day to its n-th business day is n (C-SIG-3, date.R20)."""
    start = "2026-12-22"
    assert date.difference_in_business_days(start, date.add_business_days(start, n)) == n


def test_difference_gives_invalid_input_for_a_bad_date() -> None:
    """A date that is not real is invalid_input (date.R2)."""
    error = _error_of(lambda: date.difference_in_business_days("2026-02-30", "2026-12-28"))
    assert error.kind == ErrorKind.INVALID_INPUT
    assert error.rule == "date.R2"


def test_get_holidays_lists_the_2026_national_calendar_in_date_order() -> None:
    """The 2026 national holidays, Good Friday included and optional points left out (date.R3,.

    R4, R5, R15).
    """
    days = [h.date for h in date.get_holidays(2026)]
    assert days == [
        "2026-01-01",
        "2026-04-03",
        "2026-04-21",
        "2026-05-01",
        "2026-09-07",
        "2026-10-12",
        "2026-11-02",
        "2026-11-15",
        "2026-11-20",
        "2026-12-25",
    ]
    assert {h.scope for h in date.get_holidays(2026)} == {"BR"}


def test_get_holidays_with_a_uf_adds_its_own_rows_and_keeps_the_national_ones() -> None:
    """With uf, the UF's holidays join the national ones, each with its scope (date.R6, R15)."""
    sp = date.get_holidays(2026, uf="SP")
    assert len(sp) == SP_2026
    assert Holiday("2026-07-09", "Revolução Constitucionalista de 1932", "SP") in sp


def test_get_holidays_orders_a_shared_day_by_scope_then_name() -> None:
    """On 21/04 in MG, the national Tiradentes comes before the MG row (date.R15)."""
    mg = [h for h in date.get_holidays(2026, uf="MG") if h.date == "2026-04-21"]
    assert [h.scope for h in mg] == ["BR", "MG"]


def test_get_holidays_follows_each_laws_start_year() -> None:
    """The 2023 list has no 20/11, the 2024 list does (date.R3, R14)."""
    assert len(date.get_holidays(2023)) == NATIONAL_2023
    assert "2023-11-20" not in [h.date for h in date.get_holidays(2023)]
    assert len(date.get_holidays(2024)) == NATIONAL_2024
    assert "2024-11-20" in [h.date for h in date.get_holidays(2024)]


def test_get_holidays_accepts_years_1_and_9999_and_rejects_outside_them() -> None:
    """The year is an integer 1 to 9999; the fixed holidays apply in both ends (date.R16)."""
    assert "0001-01-01" in [h.date for h in date.get_holidays(1)]
    assert "9999-12-25" in [h.date for h in date.get_holidays(9999)]
    for bad in (0, 10000):
        error = _error_of(lambda bad=bad: date.get_holidays(bad))
        assert error.kind == ErrorKind.INVALID_ARGUMENT
        assert error.field == "year"
        assert error.rule == "date.R16"
    assert (
        _error_of(lambda: date.get_holidays(cast("int", "2026"))).kind == ErrorKind.INVALID_ARGUMENT
    )


def test_get_holidays_checks_the_uf_before_the_year() -> None:
    """A held UF raises unsupported even for a year out of range (date.R7, C-SIG-12)."""
    assert _error_of(lambda: date.get_holidays(0, uf="ES")).kind == ErrorKind.UNSUPPORTED
    assert _error_of(lambda: date.get_holidays(2026, uf="ES")).kind == ErrorKind.UNSUPPORTED


def test_get_holidays_raises_invalid_argument_for_an_unknown_uf() -> None:
    """An unknown UF is an argument error on the uf field (C-NORM-9)."""
    error = _error_of(lambda: date.get_holidays(2026, uf="XX"))
    assert error.kind == ErrorKind.INVALID_ARGUMENT
    assert error.field == "uf"


@pytest.mark.parametrize(
    ("value", "words"),
    [
        ("2024-01-01", "primeiro de janeiro de dois mil e vinte e quatro"),
        ("2024-03-02", "dois de março de dois mil e vinte e quatro"),
        ("2026-12-25", "vinte e cinco de dezembro de dois mil e vinte e seis"),
        ("2024-10-10", "dez de outubro de dois mil e vinte e quatro"),
        ("2024-02-29", "vinte e nove de fevereiro de dois mil e vinte e quatro"),
        ("2024-07-21", "vinte e um de julho de dois mil e vinte e quatro"),
        ("2024-05-07", "sete de maio de dois mil e vinte e quatro"),
    ],
)
def test_convert_to_words_writes_the_day_month_and_year(value: str, words: str) -> None:
    """`<day> de <month> de <year>` in lower case; the first day is primeiro (date.R22)."""
    assert date.convert_to_words(value) == words


@pytest.mark.parametrize(
    ("month", "name"),
    [
        (1, "janeiro"),
        (2, "fevereiro"),
        (3, "março"),
        (4, "abril"),
        (5, "maio"),
        (6, "junho"),
        (7, "julho"),
        (8, "agosto"),
        (9, "setembro"),
        (10, "outubro"),
        (11, "novembro"),
        (12, "dezembro"),
    ],
)
def test_convert_to_words_names_every_month_in_portuguese(month: int, name: str) -> None:
    """Each month is its lower-case name (date.R22)."""
    assert (
        date.convert_to_words(f"2024-{month:02d}-15")
        == f"quinze de {name} de dois mil e vinte e quatro"
    )


def test_convert_to_words_writes_day_one_as_primeiro() -> None:
    """Day 1 takes the ordinal, every other day is a cardinal (date.R22, DEC-154)."""
    assert date.convert_to_words("2024-03-01") == "primeiro de março de dois mil e vinte e quatro"


@pytest.mark.parametrize(
    "value",
    ["2024-04-31", "2024-2-3", "2024-02-30", "2024-13-01", "2024-00-10", "0000-01-01", "", None],
)
def test_convert_to_words_rejects_a_value_that_is_not_an_existing_iso_date(value: str) -> None:
    """Impossible, not zero-padded, out-of-range or non-text values are invalid_input (date.R21)."""
    error = _error_of(lambda: date.convert_to_words(value))
    assert error.kind == ErrorKind.INVALID_INPUT
    assert error.rule == "date.R21"
