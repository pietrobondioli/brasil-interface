# Copyright 2023-2026 Pietro Bondioli
"""The generated signature pins: one per function, each the library function it is named for."""

import importlib
import json
import pkgutil
from pathlib import Path

import brasil_interface_apis

PIN_PREFIX = "brasil_interface_apis._pins_"


def shipped() -> int:
    """Count the catalog functions of this package with status ship and doc written."""
    root = next(
        p for p in Path(__file__).resolve().parents if (p / "spec/catalog/functions").is_dir()
    )
    return sum(
        f["status"] == "ship" and f["doc"] == "written" and f["package"] == "apis"
        for path in (root / "spec/catalog/functions").glob("*.json")
        for f in json.loads(path.read_text(encoding="utf-8"))
    )


def test_every_pin_is_the_library_function_it_names() -> None:
    """Each pin is the library function it names, and each function the catalog ships has one."""
    pins: dict[str, object] = {}
    for info in pkgutil.iter_modules(brasil_interface_apis.__path__, "brasil_interface_apis."):
        if info.name.startswith(PIN_PREFIX):
            domain = info.name.removeprefix(PIN_PREFIX)
            library = importlib.import_module(f"brasil_interface_apis.{domain}")
            for name, value in vars(importlib.import_module(info.name)).items():
                if name.startswith("pin_"):
                    assert getattr(library, name.removeprefix(f"pin_{domain}_")) is value
                    pins[name] = value
    assert len(pins) == shipped()
