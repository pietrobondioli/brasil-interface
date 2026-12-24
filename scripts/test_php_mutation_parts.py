"""The PHP mutation parts: each source file in exactly one part, the same split every time, about the same work."""

from pathlib import Path

import pytest
from php_mutation_parts import ROOT, lines_of_code, parts, sources

PHP = ROOT / "packages" / "php"


@pytest.mark.parametrize("count", [1, 2, 3, 4, 5])
def test_every_source_file_is_in_exactly_one_part(count: int) -> None:
    split = parts(PHP, count)
    joined = [name for part in split for name in part]
    assert len(split) == count
    assert sorted(joined) == sources(PHP), "a file is missing or in two parts"


def test_the_sources_are_the_files_infection_mutates(tmp_path: Path) -> None:
    (tmp_path / "src" / "Sub").mkdir(parents=True)
    (tmp_path / "apis" / "src").mkdir(parents=True)
    (tmp_path / "tests").mkdir()
    (tmp_path / "src" / "A.php").write_text("<?php\n", encoding="utf-8")
    (tmp_path / "src" / "Sub" / "B.php").write_text("<?php\n", encoding="utf-8")
    (tmp_path / "apis" / "src" / "C.php").write_text("<?php\n", encoding="utf-8")
    (tmp_path / "src" / "notes.md").write_text("", encoding="utf-8")
    (tmp_path / "tests" / "T.php").write_text("<?php\n", encoding="utf-8")
    assert sources(tmp_path) == ["apis/src/C.php", "src/A.php", "src/Sub/B.php"]


def test_lines_of_code_skips_blank_and_comment_lines(tmp_path: Path) -> None:
    file = tmp_path / "F.php"
    file.write_text("<?php\n\n// note\n# note\n/* open\n * star\n */\n$x = 1;\n", encoding="utf-8")
    assert lines_of_code(file) == 2  # "<?php" and "$x = 1;"


def test_the_split_is_stable_and_balanced(tmp_path: Path) -> None:
    sizes = {"src/Big.php": 90, "src/Mid.php": 50, "src/Small.php": 20, "src/Tiny.php": 10, "apis/src/Ten.php": 10}
    for name, size in sizes.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(f"$x{i} = 1;\n" for i in range(size)), encoding="utf-8")

    first = parts(tmp_path, 2)
    assert first == parts(tmp_path, 2), "the same files must give the same split"
    # Largest first: Big alone; Mid, then Small, to the empty part; Ten, then Tiny, to the lighter one (70, then 80).
    assert first == [["src/Big.php"], ["apis/src/Ten.php", "src/Mid.php", "src/Small.php", "src/Tiny.php"]]
