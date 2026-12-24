"""`make test-one` fails when the run ran no test, for each language with a RAN pattern (Makefile).

The runner is replaced by `cat` of a sample of its output, so the pattern alone decides: an empty run, and a run that
says "0 passed", must fail; a run with one passing test must pass.
"""

import subprocess
from pathlib import Path

import pytest
from ci_plan import ROOT

# unit: (output of a filter that matched nothing, output of a run with one passing test)
SAMPLES: dict[str, tuple[str, str]] = {
    "python": ("0 passed, 3 deselected in 0.01s\n", "1 passed in 0.02s\n"),
    "ts": (" Tests  0 passed | 1 skipped (1)\n", " Tests  1 passed (1)\n"),
    "rust": (
        "test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 3 filtered out; finished in 0.00s\n",
        "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 2 filtered out; finished in 0.01s\n",
    ),
    "csharp": (
        "Passed!  - Failed:     0, Passed:     0, Skipped:     0, Total:     0\n",
        "Passed!  - Failed:     0, Passed:     1, Skipped:     0, Total:     1\n",
    ),
    "ruby": (
        "0 runs, 0 assertions, 0 failures, 0 errors, 0 skips\n",
        "1 runs, 1 assertions, 0 failures, 0 errors, 0 skips\n",
    ),
    "go": (
        "testing: warning: no tests to run\nPASS\nok  \tgithub.com/brasil-interface/x/cpf\t0.002s\n",
        "=== RUN   TestCPF\n--- PASS: TestCPF (0.00s)\nPASS\nok  \tgithub.com/brasil-interface/x/cpf\t0.002s\n",
    ),
    "php": ("No tests executed!\n", "OK (1 test, 1 assertion)\n"),
    "elixir": (
        "Finished in 0.03 seconds\n0 tests, 0 failures, 3 excluded\n",
        "Finished in 0.03 seconds\n1 test, 0 failures\n",
    ),
}


def run_test_one(tmp_path: Path, unit: str, output: str) -> subprocess.CompletedProcess[str]:
    """Run make test-one for UNIT with its runner replaced by `cat` of OUTPUT."""
    sample = tmp_path / f"{unit}.txt"
    sample.write_text(output, encoding="utf-8")
    return subprocess.run(
        ["make", "-C", str(ROOT), "test-one", f"UNIT={unit}", "ONLY=cpf", f"TEST_ONE.{unit}=cat {sample}"],
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize("unit", sorted(SAMPLES))
def test_a_run_with_no_test_fails(tmp_path: Path, unit: str) -> None:
    result = run_test_one(tmp_path, unit, SAMPLES[unit][0])
    assert result.returncode != 0, result.stdout + result.stderr
    assert "ran no test" in result.stdout


@pytest.mark.parametrize("unit", sorted(SAMPLES))
def test_a_run_with_one_test_passes(tmp_path: Path, unit: str) -> None:
    result = run_test_one(tmp_path, unit, SAMPLES[unit][1])
    assert result.returncode == 0, result.stdout + result.stderr
