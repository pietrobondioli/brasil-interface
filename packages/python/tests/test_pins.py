# Copyright 2023-2026 Pietro Bondioli
"""The generated signature pins: one per function, each the library function it is named for."""

from brasil_interface import (
    _pins,
    _registry,
    bank,
    boleto,
    caepf,
    cei,
    cep,
    cest,
    cfop,
    cid10,
    cnh,
    cno,
    cnpj,
    cns,
    cpf,
    credit_card,
    csosn,
    cst,
    currency,
    date,
    email,
    gtin,
    iban,
    ie,
    isbn,
    legal_process,
    license_plate,
    municipality,
    nfe_key,
    nfse_key,
    passport,
    phone,
    pis,
    pix_code,
    renavam,
    rg,
    state,
    vin,
    voter_id,
)

MODULES = (
    bank,
    boleto,
    caepf,
    cei,
    cep,
    cid10,
    cest,
    cfop,
    cnh,
    cno,
    cnpj,
    cns,
    cpf,
    credit_card,
    csosn,
    cst,
    currency,
    date,
    email,
    gtin,
    iban,
    ie,
    isbn,
    license_plate,
    legal_process,
    municipality,
    nfe_key,
    nfse_key,
    passport,
    phone,
    pis,
    pix_code,
    renavam,
    rg,
    state,
    vin,
    voter_id,
)


def test_every_pin_is_the_library_function_it_names() -> None:
    """Pyright checks the signatures; this checks each pin is the function it names."""
    pins = {name: value for name, value in vars(_pins).items() if name.startswith("pin_")}
    assert len(pins) == len(_registry.REGISTRY)
    for name, value in pins.items():
        module = next(m for m in MODULES if name.startswith(f"pin_{m.__name__.split('.')[-1]}_"))
        prefix = f"pin_{module.__name__.split('.')[-1]}_"
        assert getattr(module, name.removeprefix(prefix)) is value
