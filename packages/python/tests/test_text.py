# Copyright 2023-2026 Pietro Bondioli
"""Text helpers: capitalize and remove_accents (text.R1 to text.R5)."""

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, text


def test_capitalize_upper_cases_only_the_first_letter() -> None:
    """The first letter goes to upper case, accents included, and the rest stays (text.R1)."""
    assert text.capitalize("josé da silva") == "José da silva"
    assert text.capitalize("ação") == "Ação"
    assert text.capitalize("ü") == "Ü"
    assert text.capitalize("") == ""


def test_capitalize_never_uses_locale_rules() -> None:
    """Dotless i and sharp s have no table entry, so they do not change (C-NORM-10)."""
    assert text.capitalize("\u0131sso") == "\u0131sso"
    assert text.capitalize("ßa") == "ßa"


def test_capitalize_does_not_trim() -> None:
    """A leading space is the first code point, so nothing changes (DEC-271)."""
    assert text.capitalize("  abc") == "  abc"


def test_capitalize_leaves_an_astral_first_character_alone() -> None:
    """An astral code point counts as one, and has no upper case in the table."""
    assert text.capitalize("😀abc") == "😀abc"


def test_remove_accents_folds_the_table_letters_only() -> None:
    """áàâãä, ç, éê, í, óôõ, úü and their upper case fold; nothing else changes (text.R2 to R4)."""
    assert text.remove_accents("ação") == "acao"
    assert text.remove_accents("ÇÉÍÓÚ") == "CEIOU"
    assert text.remove_accents("ÀÂÃÄÊÔÕÜ") == "AAAAEOOU"
    assert text.remove_accents("ñ ß \u0131") == "ñ ß \u0131"
    assert text.remove_accents("") == ""


def test_remove_accents_does_not_normalise_decomposed_letters() -> None:
    """A letter and a combining mark stay as they are (DEC-77)."""
    assert text.remove_accents("a\u0301") == "a\u0301"


CAP = 256


def test_accepts_256_code_points_and_counts_astral_ones_once() -> None:
    """The cap counts code points, so 256 emoji pass and 257 fail (text.R5)."""
    assert len(text.remove_accents("😀" * CAP)) == CAP
    with pytest.raises(BrasilInterfaceError) as caught:
        text.capitalize("😀" * (CAP + 1))
    assert caught.value.kind == ErrorKind.INVALID_INPUT
    assert caught.value.rule == "text.R5"


def test_rejects_a_lone_surrogate_and_accepts_a_pair() -> None:
    """A lone surrogate is not text (C-NORM-1); a valid pair is one code point."""
    for fn in (text.capitalize, text.remove_accents):
        for value in ("\ud800a", "a\udc00", "\udc80"):
            with pytest.raises(BrasilInterfaceError) as caught:
                fn(value)
            assert caught.value.kind == ErrorKind.INVALID_INPUT
            assert caught.value.rule == "text.R5"
    assert text.capitalize("\U0001f600") == "\U0001f600"


def test_rejects_a_value_that_is_not_a_string() -> None:
    """A non-string is invalid_input under text.R5 for both functions."""
    for fn in (text.capitalize, text.remove_accents):
        with pytest.raises(BrasilInterfaceError) as caught:
            fn(None)  # type: ignore[arg-type]
        assert caught.value.kind == ErrorKind.INVALID_INPUT
        assert caught.value.rule == "text.R5"
