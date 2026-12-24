# Copyright 2023-2026 Pietro Bondioli
"""Identifiers of the network functions: not text or not UTF-8 is invalid_input."""

from collections.abc import Callable
from typing import Any

import pytest

from brasil_interface_apis import bcb_focus, bcb_ptax, brasil_api, cep, ibge
from brasil_interface_apis.errors import ApiErrorKind, BrasilInterfaceApiError

LONE = "\ud800"  # a lone surrogate: not valid UTF-8 (C-NORM-1)


@pytest.mark.parametrize(
    ("call", "args"),
    [
        pytest.param(ibge.get_municipality, (None,), id="ibge-code-none"),
        pytest.param(ibge.get_municipality, (3550308,), id="ibge-code-int"),
        pytest.param(ibge.get_municipality, (LONE + "550308",), id="ibge-code-lone"),
        pytest.param(ibge.get_cnae, (None,), id="ibge-cnae-none"),
        pytest.param(cep.get_address_info, (None,), id="cep-none"),
        pytest.param(cep.get_address_info, (12345678,), id="cep-int"),
        pytest.param(brasil_api.cnpj, (None,), id="cnpj-none"),
        pytest.param(brasil_api.ddd, (None,), id="ddd-none"),
        pytest.param(brasil_api.isbn, (None,), id="isbn-none"),
        pytest.param(brasil_api.ncm, (None,), id="ncm-none"),
        pytest.param(brasil_api.ncm, (LONE,), id="ncm-lone"),
        pytest.param(bcb_ptax.get_rate, (None, "2024-01-02"), id="ptax-currency-none"),
        pytest.param(bcb_focus.get_expectations, (None,), id="focus-indicator-none"),
    ],
)
def test_a_non_string_identifier_is_invalid_input_before_any_request(
    monkeypatch: pytest.MonkeyPatch,
    call: Callable[..., object],
    args: tuple[Any, ...],
) -> None:
    """DEC-342: the kind is invalid_input and no request is sent."""

    def no_request(client: object, path: str) -> None:
        """Fail if a request is sent."""
        msg = f"a request was sent to {client!r}{path}"
        raise AssertionError(msg)

    monkeypatch.setattr("brasil_interface_apis.http._send", no_request)
    with pytest.raises(BrasilInterfaceApiError) as caught:
        call(*args)
    assert caught.value.kind is ApiErrorKind.INVALID_INPUT


def test_a_long_identifier_with_a_lone_surrogate_gives_the_length_error() -> None:
    """DEC-345: the 256-code-point cap runs before the UTF-8 check and names its rule."""
    with pytest.raises(BrasilInterfaceApiError) as caught:
        cep.get_address_info(LONE + "1" * 256)
    assert (caught.value.kind, caught.value.rule) == (ApiErrorKind.INVALID_INPUT, "cep.R1")


@pytest.mark.parametrize(
    ("call", "args", "field", "rule"),
    [
        pytest.param(ibge.get_municipality, ("1" * 257,), "code", "ibge.R2", id="ibge-code"),
        pytest.param(
            bcb_ptax.get_rate,
            ("A" * 257, "2024-01-02"),
            "currency",
            "bcbPtax.R1",
            id="ptax-currency",
        ),
        pytest.param(
            bcb_focus.get_expectations,
            ("a" * 257,),
            "indicator",
            "bcbFocus.R1",
            id="focus-indicator",
        ),
        pytest.param(
            ibge.get_municipality,
            (LONE + "1" * 256,),
            "code",
            "ibge.R2",
            id="ibge-code-lone",
        ),
    ],
)
def test_a_value_over_256_code_points_is_invalid_argument_before_any_request(
    monkeypatch: pytest.MonkeyPatch,
    call: Callable[..., object],
    args: tuple[Any, ...],
    field: str,
    rule: str,
) -> None:
    """DEC-345: a too long value has the malformed kind of its parameter, and no request is sent."""

    def no_request(client: object, path: str) -> None:
        """Fail if a request is sent."""
        msg = f"a request was sent to {client!r}{path}"
        raise AssertionError(msg)

    monkeypatch.setattr("brasil_interface_apis.http._send", no_request)
    with pytest.raises(BrasilInterfaceApiError) as caught:
        call(*args)
    assert (caught.value.kind, caught.value.field, caught.value.rule) == (
        ApiErrorKind.INVALID_ARGUMENT,
        field,
        rule,
    )


@pytest.mark.parametrize(
    "args",
    [("SP", "a" * 257, "Paulista"), ("SP", "Paulista", "a" * 257)],
    ids=["city", "street"],
)
def test_a_cep_city_or_street_over_256_code_points_is_invalid_input(
    monkeypatch: pytest.MonkeyPatch,
    args: tuple[str, str, str],
) -> None:
    """DEC-345: the cep city and street are invalid_input when short, so they are when too long."""

    def no_request(client: object, path: str) -> None:
        """Fail if a request is sent."""
        msg = f"a request was sent to {client!r}{path}"
        raise AssertionError(msg)

    monkeypatch.setattr("brasil_interface_apis.http._send", no_request)
    with pytest.raises(BrasilInterfaceApiError) as caught:
        cep.get_info_by_address(*args)
    assert (caught.value.kind, caught.value.rule) == (ApiErrorKind.INVALID_INPUT, "cep.R13")
