# Copyright 2023-2026 Pietro Bondioli
"""Voter ID (voterId.R1 to R14)."""

from typing import Any, cast

import pytest

from brasil_interface import BrasilInterfaceError, ErrorKind, voter_id


def test_valid_in_both_modes() -> None:
    """A number from the spec's worked example passes in both modes."""
    assert voter_id.is_valid("102345670388")
    assert voter_id.is_valid("102345670388", mode="strict")


def test_sp_remainder_zero_depends_on_mode() -> None:
    """For UF 01 (SP) remainder 0 accepts DV 0 only in permissive mode (R7)."""
    value = _sp_with_remainder_zero_dv(0)
    assert voter_id.is_valid(value)
    assert not voter_id.is_valid(value, mode="strict")


def test_unknown_mode_is_invalid_argument() -> None:
    """A mode other than permissive or strict raises invalid_argument (C-OPT-2)."""
    with pytest.raises(BrasilInterfaceError) as ctx:
        voter_id.is_valid("102345670388", mode=cast("Any", "loose"))
    assert ctx.value.kind == ErrorKind.INVALID_ARGUMENT


def test_uf_code_outside_range_is_invalid() -> None:
    """UF code 00 is outside 01-28 (R4)."""
    assert not voter_id.is_valid("123456780088")


def test_generate_is_valid_in_strict_mode() -> None:
    """Generated numbers pass in strict mode, so in every mode (C-MODE-3)."""
    for _ in range(50):
        value = voter_id.generate()
        assert voter_id.is_valid(value, mode="strict")
        assert voter_id.is_valid(value)


def _sp_with_remainder_zero_dv(dv1: int) -> str:
    """Return a 12-digit SP number with DV1 `dv1`, sequence sum 0 (remainder 0) and UF 01."""
    dv2 = (8 + 9 * dv1) % 11
    return f"0000000001{dv1}{dv2}"


def test_get_info_gives_uf_and_rejects_bad_check_digit() -> None:
    """UF code 03 is RJ (R10). A wrong check digit is invalid_check_digit (R11)."""
    assert voter_id.get_info("102345670388") == voter_id.VoterIdInfo(uf="RJ")
    with pytest.raises(BrasilInterfaceError) as ctx:
        voter_id.get_info("102345670389")
    assert ctx.value.kind == ErrorKind.INVALID_CHECK_DIGIT
