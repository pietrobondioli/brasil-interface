# Copyright 2023-2026 Pietro Bondioli
"""E-mail address, WHATWG syntax (email.R1 to email.R12)."""

from typing import cast

import pytest

from brasil_interface import email


@pytest.mark.parametrize(
    "value",
    [
        "pietro@example.com",
        "a@b",
        "user@localhost",
        "user@192.168.0.1",
        "user@exemplo.com.br",
        "USER@EXAMPLE.COM",
        "a..b@example.com",
        ".a@example.com",
        "a.@example.com",
        "user@example.com ",
        "user@" + "a" * 63 + ".com",
    ],
)
def test_accepts_the_whatwg_syntax(value: str) -> None:
    """Values the WHATWG production accepts pass; the trim runs first (R1, R3 to R7)."""
    assert email.is_valid(value)


@pytest.mark.parametrize(
    "value",
    [
        "",
        "   ",
        "user name@example.com",
        "user@ex ample.com",
        '"a b"@example.com',
        "user@@example.com",
        "a@b@c",
        "user@-example.com",
        "user@example-.com",
        "user@example.com.",
        "user@exa_mple.com",
        "usuário@exemplo.com.br",
        "user@" + "a" * 64 + ".com",
        "user",
        "@example.com",
    ],
)
def test_rejects_what_the_syntax_rejects(value: str) -> None:
    """Empty, spaces, quoted local parts, two @, bad labels, non-ASCII: false (R3, R4, R8, R9)."""
    assert not email.is_valid(value)


def test_a_value_that_is_not_text_is_false() -> None:
    """A non-string is not a value: false, never an error (R11, C-NORM-1)."""
    assert not email.is_valid(cast("str", None))
    assert not email.is_valid(cast("str", 42))


def test_the_cap_counts_the_raw_value_before_the_trim() -> None:
    """256 raw code points pass after trim; 257 are false whatever they hold (R2)."""
    assert email.is_valid(" " * 253 + "a@b")
    assert not email.is_valid(" " * 254 + "a@b")
