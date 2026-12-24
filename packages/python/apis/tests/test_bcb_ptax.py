# Copyright 2023-2026 Pietro Bondioli
"""PTAX: the currency text limit and a whole-number rate (bcbPtax.R1, R4)."""

from collections.abc import Callable

import pytest

from brasil_interface_apis import bcb_ptax
from brasil_interface_apis.errors import ApiErrorKind, BrasilInterfaceApiError
from tests.support import Request


def test_a_currency_longer_than_256_code_points_is_invalid_argument_before_any_request(
    offline: Callable[[str], list[Request]],
) -> None:
    """The cap counts code points before the trim (C-NORM-8), and no request is sent."""
    requests = offline('{"value": []}')
    with pytest.raises(BrasilInterfaceApiError) as caught:
        bcb_ptax.get_rate("U" * 257, "2024-03-15")
    assert (caught.value.kind, caught.value.field) == (ApiErrorKind.INVALID_ARGUMENT, "currency")
    assert requests == []


def test_a_whole_number_rate_is_written_without_a_point(
    offline: Callable[[str], list[Request]],
) -> None:
    """A JSON integer rate is its digits, the same text the decimal rule gives (bcbPtax.R4)."""
    offline(
        '{"value": [{"tipoBoletim": "Fechamento PTAX",'
        ' "dataHoraCotacao": "2024-03-15 13:00:00.000",'
        ' "cotacaoCompra": 5, "cotacaoVenda": 5.50}]}',
    )
    rate = bcb_ptax.get_rate("USD", "2024-03-15")
    assert rate is not None
    assert (rate.buy, rate.sell) == ("5", "5.5")
