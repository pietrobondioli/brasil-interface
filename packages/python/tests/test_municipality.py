# Copyright 2023-2026 Pietro Bondioli
"""Municipality list and listByAreaCode (municipality.R10, R11)."""

from brasil_interface import municipality

MUNICIPALITIES = 5571


def test_list_gives_every_municipality_in_code_order() -> None:
    """The table has 5571 rows; the first and last are fixed (municipality.R10)."""
    everyone = municipality.list()
    assert len(everyone) == MUNICIPALITIES
    assert everyone[0] == municipality.MunicipalityInfo(
        code="1100015",
        name="Alta Floresta D'Oeste",
        uf="RO",
    )
    assert everyone[-1] == municipality.MunicipalityInfo(code="5300108", name="Brasília", uf="DF")
