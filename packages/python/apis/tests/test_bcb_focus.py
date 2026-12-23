# Copyright 2023-2026 Pietro Bondioli
"""Focus: a decimal in exponent form is an upstream shape error (bcbFocus.R3, brasilApi.R18)."""

from collections.abc import Callable

import pytest

from brasil_interface_apis import bcb_focus
from brasil_interface_apis.errors import ApiErrorKind, BrasilInterfaceApiError
from tests.support import Request


def test_an_exponent_in_a_decimal_field_is_upstream(
    offline: Callable[[str], list[Request]],
) -> None:
    """A number written as `1e-07` has no short decimal text, so the reply shape is refused."""
    offline(
        '{"value": [{"Indicador": "IPCA", "IndicadorDetalhe": null, "Data": "2026-12-18",'
        ' "DataReferencia": "2030", "Media": 3.8, "Mediana": 1e-07, "DesvioPadrao": 0.5,'
        ' "Minimo": null, "Maximo": null, "numeroRespondentes": null, "baseCalculo": 0}]}',
    )
    with pytest.raises(BrasilInterfaceApiError) as caught:
        bcb_focus.get_expectations("IPCA")
    assert caught.value.kind == ApiErrorKind.UPSTREAM
