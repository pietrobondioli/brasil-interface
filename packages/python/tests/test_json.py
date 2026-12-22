# Copyright 2023-2026 Pietro Bondioli
"""Records from JSON and back, at the eval boundary (C-NAME-5)."""

from dataclasses import dataclass

import pytest

from brasil_interface._json import record, to_json
from brasil_interface.errors import BrasilInterfaceError, ErrorKind


@dataclass(frozen=True, slots=True)
class Pair:
    """A record with two snake_case fields."""

    pix_key: str = ""
    merchant_name: str = ""


@dataclass(frozen=True, slots=True)
class Required:
    """A record with a field that has no default."""

    pix_key: str


def test_record_reads_camel_case_keys_as_snake_case() -> None:
    """A JSON object becomes the record with its keys in snake_case."""
    assert record("demo.build", Pair, {"pixKey": "a", "merchantName": "b"}) == Pair("a", "b")


def test_record_refuses_a_key_it_does_not_declare() -> None:
    """A typo in a field name is an error that names it, and so is the snake_case name."""
    for key in ("ammount", "pix_key"):
        with pytest.raises(BrasilInterfaceError) as caught:
            record("demo.build", Pair, {key: "a"})
        error = caught.value
        assert (error.kind, error.function, error.field) == (
            ErrorKind.INVALID_ARGUMENT,
            "demo.build",
            key,
        )


def test_record_passes_a_value_that_is_not_an_object_through() -> None:
    """The library refuses a non-object record, so it must reach the library unchanged."""
    got: object = record("demo.build", Pair, "not an object")
    assert got == "not an object"


def test_to_json_writes_lower_camel_fields() -> None:
    """Records leave as objects with lowerCamel keys."""
    assert to_json(Pair("a", "b")) == {"pixKey": "a", "merchantName": "b"}


def test_record_names_a_required_field_that_is_missing() -> None:
    """A field with no default must be given: pixCode.R34 names it."""
    with pytest.raises(BrasilInterfaceError) as caught:
        record("demo.build", Required, {})
    error = caught.value
    assert (error.kind, error.field, error.rule) == (
        ErrorKind.INVALID_ARGUMENT,
        "pixKey",
        "pixCode.R34",
    )
