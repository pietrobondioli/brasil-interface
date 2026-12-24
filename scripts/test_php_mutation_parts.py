"""The PHP mutation parts: each source file in exactly one part, the same split every time, about the same work."""

import json
import re
from pathlib import Path

import pytest
from php_mutation_parts import PHP, main, part_paths, parts, sources, statements


def infection_selects(positional: list[str], real_path: str) -> bool:
    """Infection's rule for a positional path: an unanchored match of the escaped path on the file's real path."""
    return any(re.search(re.escape(path), real_path) for path in positional)


def php_tree(tmp_path: Path, directories: list[str], files: dict[str, str]) -> Path:
    """Write an infection.json5 with these source directories and these php files, return the tree root."""
    (tmp_path / "infection.json5").write_text(json.dumps({"source": {"directories": directories}}), encoding="utf-8")
    for name, text in files.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text, encoding="utf-8")
    return tmp_path


@pytest.mark.parametrize("count", [1, 2, 3, 4, 5, 12])
def test_every_source_file_is_in_exactly_one_part(count: int) -> None:
    split = parts(PHP, count)
    joined = [name for part in split for name in part]
    assert len(split) == count
    assert sorted(joined) == sources(PHP), "a file is missing or in two parts"


@pytest.mark.parametrize("count", [1, 5])
def test_infection_selects_every_source_in_exactly_one_part(count: int) -> None:
    # Infection's own matching rule, on the paths the parts pass it: no file twice, no file left out.
    php = PHP.resolve()
    positional = [part_paths(php, part, count) for part in range(count)]
    for name in sources(php):
        real = str((php / name).resolve())
        selected = [part for part, paths in enumerate(positional) if infection_selects(paths, real)]
        assert len(selected) == 1, f"{name} is selected by parts {selected} of {count}"


def test_a_relative_path_also_selects_a_file_with_the_same_suffix(tmp_path: Path) -> None:
    # Why the parts pass absolute paths: "src/Date.php" matches apis/src/Date.php too (Gemini review, PR 84).
    php = php_tree(tmp_path, ["src", "apis/src"], {"src/Date.php": "<?php\n", "apis/src/Date.php": "<?php\n"})
    apis = str((php / "apis/src/Date.php").resolve())
    assert infection_selects(["src/Date.php"], apis)
    assert not infection_selects([str((php / "src/Date.php").resolve())], apis)


def test_the_sources_are_read_from_infection_config(tmp_path: Path) -> None:
    # The config names lib/, not src/: a copied list of directories would still answer src/ and fail here.
    php = php_tree(tmp_path, ["lib"], {"lib/X.php": "<?php\n", "src/A.php": "<?php\n", "lib/notes.md": ""})
    assert sources(php) == ["lib/X.php"]


def test_the_sources_are_only_php_under_the_configured_directories(tmp_path: Path) -> None:
    php = php_tree(
        tmp_path,
        ["src", "apis/src"],
        {"src/A.php": "<?php\n", "src/Sub/B.php": "<?php\n", "apis/src/C.php": "<?php\n", "tests/T.php": "<?php\n"},
    )
    assert sources(php) == ["apis/src/C.php", "src/A.php", "src/Sub/B.php"]


def test_statements_skip_blank_comment_and_data_lines(tmp_path: Path) -> None:
    file = tmp_path / "F.php"
    file.write_text(
        "<?php\n\n// note;\n# note;\n/* open\n * star;\n */\n$x = 1;\n    'A' => [1, 2],\n];\n", encoding="utf-8"
    )
    assert statements(file) == 2  # "$x = 1;" and the closing "];"; "<?php" ends no statement


def test_the_split_is_stable_and_balanced(tmp_path: Path) -> None:
    sizes = {"src/Big.php": 90, "src/Mid.php": 50, "src/Small.php": 20, "src/Tiny.php": 10, "apis/src/Ten.php": 10}
    php = php_tree(tmp_path, ["src", "apis/src"], {})
    for name, size in sizes.items():
        path = php / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(f"$x{i} = 1;\n" for i in range(size)), encoding="utf-8")

    first = parts(php, 2)
    assert first == parts(php, 2), "the same files must give the same split"
    # Largest first: Big alone; Mid, then Small, to the empty part; Ten, then Tiny, to the lighter one (70, then 80).
    assert first == [["src/Big.php"], ["apis/src/Ten.php", "src/Mid.php", "src/Small.php", "src/Tiny.php"]]


def test_every_part_of_the_real_split_has_statements() -> None:
    for count in (5, 12):
        for part in parts(PHP, count):
            assert sum(statements(PHP / name) for name in part) > 0, f"a part of {count} has no statement"


def test_a_part_with_no_file_is_an_error_not_an_empty_list(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    php = php_tree(tmp_path, ["src"], {"src/A.php": "<?php\n$x = 1;\n", "src/B.php": "<?php\n$x = 1;\n"})
    assert main(["x", "2/3", str(php)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "part 2 of 3 has no file" in captured.err
