# Copyright 2023-2026 Pietro Bondioli
"""CEP city and street that are not text (C-NORM-1): invalid_input before any request."""

from collections.abc import Callable
from typing import cast

import pytest

from brasil_interface_apis import cep
from brasil_interface_apis.errors import ApiErrorKind, BrasilInterfaceApiError
from tests.support import Answer, Recorder

Serve = Callable[[list[Answer]], tuple[str, Recorder]]
Case = tuple[str, str, str]

LONE_SURROGATE: list[Case] = [
    ("S\ud800ao", "Paulista", "city"),
    ("Sao", "\udc00Paulista", "street"),
]


@pytest.mark.parametrize(("city", "street", "field"), LONE_SURROGATE)
def test_a_lone_surrogate_is_invalid_input_before_any_request(
    serve: Serve,
    city: str,
    street: str,
    field: str,
) -> None:
    """The value is refused on entry, so the server sees no request (cep.R13, C-NORM-1)."""
    url, recorder = serve([Answer(body="[]")])
    with pytest.raises(BrasilInterfaceApiError) as caught:
        cep.get_info_by_address("SP", city, street, base_url=url)
    assert caught.value.kind == ApiErrorKind.INVALID_INPUT
    assert caught.value.field == field
    assert recorder.requests == []


@pytest.mark.parametrize("city", [None, 5])
def test_a_city_that_is_not_text_is_invalid_input_before_any_request(
    serve: Serve,
    city: object,
) -> None:
    """A value that is not a string is not a value, so the server sees no request (C-NORM-1)."""
    url, recorder = serve([Answer(body="[]")])
    with pytest.raises(BrasilInterfaceApiError) as caught:
        cep.get_info_by_address("SP", cast("str", city), "Paulista", base_url=url)
    assert caught.value.kind == ApiErrorKind.INVALID_INPUT
    assert caught.value.field == "city"
    assert recorder.requests == []
