# Copyright 2023-2026 Pietro Bondioli
"""Boleto generate (boleto.R4, R17, R20, R26)."""

from brasil_interface import boleto


def test_generated_values_pass_is_valid_and_get_info() -> None:
    """Plain and formatted draws are valid, and get_info accepts each one."""
    for _ in range(200):
        barcode = boleto.generate()
        assert boleto.is_valid(barcode)
        boleto.get_info(barcode)

        line = boleto.generate(formatted=True)
        assert boleto.is_valid(line)
        boleto.get_info(line)
