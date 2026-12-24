# Copyright 2023-2026 Pietro Bondioli
"""What an error says besides its kind: function, argument and message (C-ERR-3)."""

from collections.abc import Callable
from typing import cast

import pytest

from brasil_interface import (
    BrasilInterfaceError,
    ErrorKind,
    boleto,
    cnpj,
    cpf,
    currency,
    date,
    pis,
    voter_id,
)

NOT_A_BOOL = cast("bool", "yes")
BARCODE = "00196100000000123450000001234567890123456789"


@pytest.mark.parametrize(
    ("call", "kind", "function", "field"),
    [
        (
            lambda: cpf.format("72424561770", obfuscate=NOT_A_BOOL),
            "invalid_argument",
            "cpf.format",
            "obfuscate",
        ),
        (
            lambda: cpf.generate(formatted=NOT_A_BOOL),
            "invalid_argument",
            "cpf.generate",
            "formatted",
        ),
        (
            lambda: cnpj.generate(formatted=NOT_A_BOOL),
            "invalid_argument",
            "cnpj.generate",
            "formatted",
        ),
        (
            lambda: pis.generate(formatted=NOT_A_BOOL),
            "invalid_argument",
            "pis.generate",
            "formatted",
        ),
        (lambda: date.get_holidays(0), "invalid_argument", "date.getHolidays", "year"),
        (
            lambda: boleto.get_info(BARCODE, as_of="2026-02-30"),
            "invalid_argument",
            "boleto.getInfo",
            "asOf",
        ),
        (lambda: cpf.get_info("72424561771"), "invalid_check_digit", "cpf.getInfo", None),
        (lambda: voter_id.get_info("102345670389"), "invalid_check_digit", "voterId.getInfo", None),
        (lambda: boleto.get_info("x"), "invalid_input", "boleto.getInfo", None),
        (lambda: currency.format("x"), "invalid_input", "currency.format", None),
        (
            lambda: currency.convert_to_words("1000000000000"),
            "out_of_range",
            "currency.convertToWords",
            None,
        ),
    ],
)
def test_error_names_its_function_and_field(
    call: Callable[[], object],
    kind: str,
    function: str,
    field: str | None,
) -> None:
    """Every error has a message, and the two names are the spec's."""
    with pytest.raises(BrasilInterfaceError) as caught:
        call()
    error = caught.value
    assert (error.kind, error.function, error.field) == (ErrorKind(kind), function, field)
    assert error.message


@pytest.mark.parametrize(
    "good_friday",
    [
        "1818-03-20",
        "1886-04-23",
        "1943-04-23",
        "1954-04-16",
        "1981-04-17",
        "2008-03-21",
        "2038-04-23",
        "2049-04-16",
        "2076-04-17",
        "2100-03-26",
        "2285-03-20",
    ],
)
def test_good_friday_is_two_days_before_easter(good_friday: str) -> None:
    """Published Easter dates over several centuries, first and last possible days included."""
    days = [
        h.date for h in date.get_holidays(int(good_friday[:4])) if h.name == "Sexta-feira Santa"
    ]
    assert days == [good_friday]


def test_holiday_years_run_from_1_to_9999() -> None:
    """Both ends are taken (date.R6)."""
    assert date.get_holidays(1)
    assert date.get_holidays(9999)
