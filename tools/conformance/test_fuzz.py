"""The fuzzer: 300 draws reach every class, and differences are counted and printed."""

import runpy
import shlex
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

from tools.conformance import fuzz, pilots

SILENT = """
import json
for line in sys.stdin:
    sys.stdout.write(json.dumps({"unknown": "not modelled"}) + "\\n")
    sys.stdout.flush()
"""
BOGUS = """
import json
for line in sys.stdin:
    sys.stdout.write(json.dumps({"returns": "bogus"}) + "\\n")
    sys.stdout.flush()
"""


def test_main_exits_0_when_the_library_matches_the_oracle(
    contract: list[str],
    package: Callable[[str, list[str], list[str]], Path],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Identical programs have no differences; 300 draws reach every class, cnh and the pilot domains included."""
    pkg = package("pkg", contract, [])
    argv = [
        "fuzz",
        str(pkg),
        "--oracle",
        shlex.join(contract),
        "--domains",
        ",".join(["cpf", "voterId", "cnh", *pilots.DRAWS]),
        "--n",
        "300",
        "--seed",
        "1",
    ]
    monkeypatch.setattr(sys, "argv", argv)
    with pytest.raises(SystemExit) as exc:
        fuzz.main()
    assert exc.value.code == 0
    out = capsys.readouterr().out
    assert "0 differences in " in out
    listed = out.split("not compared, cases only: ")[1].strip().split(", ")
    assert {"cpf.generate", "pis.isValid", "ibge.listStates"} <= set(listed)
    assert not {"cpf.isValid", "cpf.getInfo", "boleto.parse"} & set(listed)


def test_main_prints_the_first_20_differences_and_exits_1(
    contract: list[str],
    program: Callable[[str, str], list[str]],
    package: Callable[[str, list[str], list[str]], Path],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A library that always answers differently prints MAX_PRINTED lines and the total."""
    pkg = package("pkg", program("bogus.py", BOGUS), [])
    argv = ["fuzz", str(pkg), "--oracle", shlex.join(contract), "--domains", "cpf", "--n", "10", "--seed", "2"]
    monkeypatch.setattr(sys, "argv", argv)
    with pytest.raises(SystemExit) as exc:
        fuzz.main()
    assert exc.value.code == 1
    out = capsys.readouterr().out
    assert out.count("DIFF ") == fuzz.MAX_PRINTED
    assert "differences in 40 compared requests of 4 functions" in out


def test_main_fails_when_the_oracle_answers_nothing(
    contract: list[str],
    program: Callable[[str, str], list[str]],
    package: Callable[[str, list[str], list[str]], Path],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Zero differences in zero comparisons is a failure, not a pass."""
    oracle = shlex.join(program("silent.py", SILENT))
    pkg = package("pkg", contract, [])
    monkeypatch.setattr(sys, "argv", ["fuzz", str(pkg), "--oracle", oracle, "--domains", "cpf", "--n", "2"])
    with pytest.raises(SystemExit) as exc:
        fuzz.main()
    assert exc.value.code == f"fuzz {pkg}: no request was compared for cpf"
    out = capsys.readouterr().out
    assert "0 differences in 0 compared requests of 0 functions, 8 the oracle has no answer for" in out


@pytest.mark.parametrize(("domains", "empty"), [("cpf,pis", "pis"), ("", "any domain")])
def test_main_fails_when_a_named_domain_was_not_compared(
    contract: list[str],
    package: Callable[[str, list[str], list[str]], Path],
    monkeypatch: pytest.MonkeyPatch,
    domains: str,
    empty: str,
) -> None:
    """One draw reaches cpf only, so pis was never compared. No domain at all is a failure too."""
    pkg = package("pkg", contract, [])
    n = "1" if domains else "0"
    monkeypatch.setattr(
        sys, "argv", ["fuzz", str(pkg), "--oracle", shlex.join(contract), "--domains", domains, "--n", n]
    )
    with pytest.raises(SystemExit) as exc:
        fuzz.main()
    assert exc.value.code == f"fuzz {pkg}: no request was compared for {empty}"


def test_main_without_seed_prints_the_seed_it_used(
    contract: list[str],
    package: Callable[[str, list[str], list[str]], Path],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Without --seed, a fresh seed is drawn and printed."""
    pkg = package("pkg", contract, [])
    argv = ["fuzz", str(pkg), "--oracle", shlex.join(contract), "--domains", "cpf", "--n", "2"]
    monkeypatch.setattr(sys, "argv", argv)
    with pytest.raises(SystemExit) as exc:
        fuzz.main()
    assert exc.value.code == 0
    assert " seed=" in capsys.readouterr().out


def test_fuzz_prints_help_when_run_as_a_script(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Running the module as __main__ reaches main, which parses arguments."""
    monkeypatch.setattr(sys, "argv", ["fuzz", "--help"])
    with pytest.raises(SystemExit) as exc:
        runpy.run_path(fuzz.__file__, run_name="__main__")
    assert exc.value.code == 0
    assert "usage" in capsys.readouterr().out
