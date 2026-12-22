# Copyright 2023-2026 Pietro Bondioli
"""Bank: the STR participants (bank.R1 to bank.R8)."""

from itertools import pairwise
from typing import cast

import pytest

from brasil_interface import bank

PARTICIPANTS = 474


def test_finds_a_participant_by_its_clearing_code_after_trimming() -> None:
    """A 3-digit code finds the row, with Sim read as True (bank.R2, bank.R8)."""
    assert bank.get_by_code("001") == bank.BankInfo(
        ispb="00000000",
        short_name="BCO DO BRASIL S.A.",
        code="001",
        participates_in_compe=True,
        main_access="RSFN",
        full_name="Banco do Brasil S.A.",
        start_date="2002-04-22",
    )
    got_341 = bank.get_by_code(" 341 ")
    assert got_341 is not None
    assert got_341.ispb == "60701190"
    got_104 = bank.get_by_code("104")
    assert got_104 is not None
    assert got_104.short_name == "CAIXA ECONOMICA FEDERAL"


def test_finds_a_participant_by_its_ispb_with_no_code_when_it_has_none() -> None:
    """A participant with no clearing code has None, and Não gives False (DEC-110)."""
    by_ispb = bank.get_by_ispb("00000000")
    assert by_ispb is not None
    assert by_ispb.code == "001"
    bacen = bank.get_by_ispb("00038166")
    assert bacen is not None
    assert (bacen.short_name, bacen.code, bacen.participates_in_compe) == ("Bacen", None, False)
    b3 = bank.get_by_ispb(" 28719664 ")
    assert b3 is not None
    assert (b3.short_name, b3.code) == ("Balcão B3", None)


@pytest.mark.parametrize(
    "key",
    ["000", "0", "1", "01", "n/a", "", "\uff11\uff12\uff13", "0" * 257, 341],
)
def test_get_by_code_gives_none_for_an_absent_malformed_or_non_text_key(key: object) -> None:
    """A key that is absent, malformed or not text gives None (C-NULL-1)."""
    assert bank.get_by_code(cast("str", key)) is None


@pytest.mark.parametrize("key", ["0000000", "000000000", "0000000a", "001", 0])
def test_get_by_ispb_gives_none_for_an_absent_malformed_or_non_text_key(key: object) -> None:
    """A key that is absent, malformed or not text gives None (C-NULL-1)."""
    assert bank.get_by_ispb(cast("str", key)) is None


def test_list_gives_the_474_participants_in_ascending_ispb_order() -> None:
    """All rows, ascending by ISPB (bank.R7)."""
    everyone = bank.list()
    assert len(everyone) == PARTICIPANTS
    assert everyone[0].ispb == "00000000"
    assert all(a.ispb < b.ispb for a, b in pairwise(everyone))
