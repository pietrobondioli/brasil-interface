# Copyright 2023-2026 Pietro Bondioli
"""Names in the eval JSON are lowerCamel (C-NAME-5)."""

from brasil_interface_apis._json import camel


def test_camel_capitalizes_every_part_after_the_first() -> None:
    """Each underscore starts a capital, however many there are."""
    assert camel("class_code") == "classCode"
    assert camel("a_b_c") == "aBC"
    assert camel("plain") == "plain"
