"""Fixtures: eval programs written as Python scripts under tmp_path, and package directories."""

import json
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PREAMBLE = f"import sys\nsys.path.insert(0, {str(ROOT)!r})\n"


@pytest.fixture
def program(tmp_path: Path) -> Callable[[str, str], list[str]]:
    """Write a script under tmp_path and return the argv that runs it from any directory."""

    def make(name: str, body: str) -> list[str]:
        path = tmp_path / name
        path.write_text(PREAMBLE + body)
        return [sys.executable, "-E", "-s", str(path)]

    return make


@pytest.fixture
def contract(program: Callable[[str, str], list[str]]) -> list[str]:
    """Return the contract interpreter as an eval program."""
    return program("contract.py", "from tools.contract.eval import main\nmain()\n")


@pytest.fixture
def package(tmp_path: Path) -> Callable[..., Path]:
    """Write a package directory whose conformance.json names the eval argv, the na tags and the package.

    It is marked as an oracle, whose errors carry no message, rule or field: the contract interpreter is one.
    """

    def make(name: str, argv: list[str], na_tags: list[str], ships: str = "core", *, oracle: bool = True) -> Path:
        pkg = tmp_path / name
        pkg.mkdir()
        conf = {"eval": argv, "na_tags": na_tags, "package": ships, "oracle": oracle}
        (pkg / "conformance.json").write_text(json.dumps(conf))
        return pkg

    return make
