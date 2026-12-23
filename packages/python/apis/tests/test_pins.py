# Copyright 2023-2026 Pietro Bondioli
"""The generated signature pins: one per function, each the library function it is named for."""

from brasil_interface_apis import _pins, _registry, bcb_sgs, brasil_api, cep, ibge

MODULES = (bcb_sgs, brasil_api, cep, ibge)


def test_every_pin_is_the_library_function_it_names() -> None:
    """Pyright checks the signatures; this checks each pin is the function it names."""
    pins = {name: value for name, value in vars(_pins).items() if name.startswith("pin_")}
    assert len(pins) == len(_registry.REGISTRY)
    for name, value in pins.items():
        module = next(m for m in MODULES if name.startswith(f"pin_{m.__name__.split('.')[-1]}_"))
        prefix = f"pin_{module.__name__.split('.')[-1]}_"
        assert getattr(module, name.removeprefix(prefix)) is value
