"""Tests for mutation_survivors: one report per tool, in the shape the tool writes it."""

import json
from pathlib import Path

import pytest
from mutation_survivors import main, render, survivors


def write(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data if isinstance(data, str) else json.dumps(data))


def stryker_file(*statuses: str) -> dict[str, object]:
    return {
        "mutants": [
            {
                "status": s,
                "mutatorName": "EqualityOperator",
                "replacement": "a <= b",
                "location": {"start": {"line": i}},
            }
            for i, s in enumerate(statuses, 1)
        ]
    }


def test_stryker_js_paths_are_from_the_package(tmp_path: Path) -> None:
    report = {
        "files": {
            "src/cpf.ts": stryker_file("Killed", "Survived", "NoCoverage"),
            "src/cnpj.ts": stryker_file("Survived"),
        }
    }
    write(tmp_path / "packages/ts/reports/mutation/mutation.json", report)
    assert survivors("packages/ts", ["packages/ts/src/cpf.ts"], tmp_path) == [
        ("packages/ts/src/cpf.ts", 2, "EqualityOperator: a <= b"),
        ("packages/ts/src/cpf.ts", 3, "EqualityOperator: a <= b"),
    ]


def test_stryker_net_paths_are_absolute(tmp_path: Path) -> None:
    source = tmp_path / "packages/csharp/apis/src/Api/Ibge.cs"
    write(
        tmp_path / "packages/csharp/reports/mutation-apis/reports/mutation-report.json",
        {"files": {str(source): stryker_file("Survived")}},
    )
    assert survivors("packages/csharp", ["packages/csharp/apis/src/Api/Ibge.cs"], tmp_path) == [
        ("packages/csharp/apis/src/Api/Ibge.cs", 1, "EqualityOperator: a <= b"),
    ]


def test_pit(tmp_path: Path) -> None:
    def mutation(status: str, line: int) -> str:
        return (
            f"<mutation detected='false' status='{status}' numberOfTestsRun='3'><sourceFile>Cpf.java</sourceFile>"
            f"<mutatedClass>br.com.bi.Cpf</mutatedClass><lineNumber>{line}</lineNumber>"
            f"<description>changed conditional boundary</description></mutation>"
        )

    xml = (
        "<mutations>"
        + "\n".join([mutation("KILLED", 1), mutation("SURVIVED", 2), mutation("NO_COVERAGE", 3)])
        + "</mutations>"
    )
    write(tmp_path / "packages/java/apis/target/pit-reports/mutations.xml", xml)
    path = "packages/java/apis/src/main/java/br/com/bi/Cpf.java"
    assert survivors("packages/java", [path], tmp_path) == [
        (path, 2, "changed conditional boundary"),
        (path, 3, "changed conditional boundary"),
    ]


def test_gremlins_reads_the_apis_module_next_to_go(tmp_path: Path) -> None:
    mutations = [
        {"status": s, "line": i, "type": "INVERT_LOGICAL"} for i, s in enumerate(["KILLED", "LIVED", "NOT COVERED"])
    ]
    write(
        tmp_path / "packages/go/brasilinterface-apis/coverage/gremlins.json",
        {"files": [{"file_name": "ibge/ibge.go", "mutations": mutations}]},
    )
    path = "packages/go/brasilinterface-apis/ibge/ibge.go"
    assert survivors("packages/go/brasilinterface", [path], tmp_path) == [
        (path, 1, "INVERT_LOGICAL"),
        (path, 2, "INVERT_LOGICAL"),
    ]


def test_cargo_mutants(tmp_path: Path) -> None:
    def outcome(summary: str, line: int) -> dict[str, object]:
        name = f"core/src/cpf.rs:{line}:5: replace == with !="
        return {
            "scenario": {"Mutant": {"name": name, "file": "core/src/cpf.rs", "span": {"start": {"line": line}}}},
            "summary": summary,
        }

    outcomes = [{"scenario": "Baseline", "summary": "Success"}, outcome("CaughtMutant", 1), outcome("MissedMutant", 2)]
    write(tmp_path / "packages/rust/core/mutants.out/outcomes.json", {"outcomes": outcomes})
    assert survivors("packages/rust", ["packages/rust/core/src/cpf.rs"], tmp_path) == [
        ("packages/rust/core/src/cpf.rs", 2, "core/src/cpf.rs:2:5: replace == with !="),
    ]


def test_infection(tmp_path: Path) -> None:
    def row(line: int) -> dict[str, object]:
        path = str(tmp_path / "packages/php/src/Cpf.php")
        return {"mutator": {"mutatorName": "GreaterThan", "originalFilePath": path, "originalStartLine": line}}

    write(
        tmp_path / "packages/php/build/infection.json", {"escaped": [row(4)], "uncovered": [row(9)], "killed": [row(1)]}
    )
    assert survivors("packages/php", ["packages/php/src/Cpf.php"], tmp_path) == [
        ("packages/php/src/Cpf.php", 4, "GreaterThan"),
        ("packages/php/src/Cpf.php", 9, "GreaterThan"),
    ]


def test_mutmut(tmp_path: Path) -> None:
    codes = {
        "brasil_interface.cpf.x_parse__mutmut_1": 1,
        "brasil_interface.cpf.x_parse__mutmut_2": 0,
        "brasil_interface.cpf.x_f__mutmut_1": 33,
    }
    write(tmp_path / "packages/python/mutants/src/brasil_interface/cpf.py.meta", {"exit_code_by_key": codes})
    path = "packages/python/src/brasil_interface/cpf.py"
    assert survivors("packages/python", [path], tmp_path) == [
        (path, None, "x_f__mutmut_1"),
        (path, None, "x_parse__mutmut_2"),
    ]


def test_no_report_and_no_change_list_nothing(tmp_path: Path) -> None:
    write(tmp_path / "packages/ts/reports/mutation/mutation.json", {"files": {"src/cpf.ts": stryker_file("Survived")}})
    assert survivors("packages/ts", [], tmp_path) == []
    assert survivors("packages/dart", ["packages/dart/lib/cpf.dart"], tmp_path) == []


def test_main_prints_a_markdown_list(capsys: pytest.CaptureFixture[str]) -> None:
    main(["packages/none"])
    assert capsys.readouterr().out == "## Surviving mutants: packages/none\n\nNone.\n"


def test_gremlins_marks_an_errored_mutant(tmp_path: Path) -> None:
    report = tmp_path / "packages/go/brasilinterface/coverage/gremlins.json"
    report.parent.mkdir(parents=True)
    report.write_text(
        json.dumps(
            {
                "files": [
                    {"file_name": "x.go", "mutations": [{"status": "ERRORED", "line": 3, "type": "INVERT_LOGICAL"}]}
                ]
            }
        )
    )
    found = survivors("packages/go/brasilinterface", ["packages/go/brasilinterface/x.go"], tmp_path)
    assert found == [("packages/go/brasilinterface/x.go", 3, "INVERT_LOGICAL (errored: not killed)")]


def test_mutant_text_stays_on_one_line() -> None:
    # A replacement with a newline must not start a log line with a workflow command (::error::, ::add-mask::, ##[).
    text = "CONDITIONALS_BOUNDARY\n::error::boom\r\n::add-mask::secret\n##[group]x"
    out = render("packages/go/brasilinterface", [("packages/go/brasilinterface/x.go", 3, text)]).splitlines()
    survivor_lines = [line for line in out if line.startswith("- ")]
    assert len(survivor_lines) == 1
    assert "\\n::error::boom\\r\\n::add-mask::secret\\n##[group]x" in survivor_lines[0]
    assert not [line for line in out if line.startswith(("::", "##["))]
