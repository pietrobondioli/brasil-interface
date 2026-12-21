# Copyright 2023-2026 Pietro Bondioli
"""Records from JSON and back, at the eval boundary (C-NAME-5)."""

from dataclasses import dataclass

from brasil_interface._json import record, to_json


@dataclass(frozen=True, slots=True)
class Pair:
    """A record with two snake_case fields."""

    pix_key: str = ""
    merchant_name: str = ""


def test_record_reads_camel_case_keys_as_snake_case() -> None:
    """A JSON object becomes the record with its keys in snake_case."""
    assert record(Pair, {"pixKey": "a", "merchantName": "b"}) == Pair("a", "b")


def test_record_passes_a_value_that_is_not_an_object_through() -> None:
    """The library refuses a non-object record, so it must reach the library unchanged."""
    got: object = record(Pair, "not an object")
    assert got == "not an object"


def test_to_json_writes_lower_camel_fields() -> None:
    """Records leave as objects with lowerCamel keys."""
    assert to_json(Pair("a", "b")) == {"pixKey": "a", "merchantName": "b"}
