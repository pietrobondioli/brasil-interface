"""Tests that pack_check finds test-only modules in every archive kind, nested archives included."""

import io
import json
import tarfile
import zipfile
from pathlib import Path

import pytest
from pack_check import ROOT_NOTICE, copy_duties, is_test_only, main, notice_tables


def tar(files: dict[str, bytes]) -> bytes:
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w:gz") as t:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            t.addfile(info, io.BytesIO(data))
        d = tarfile.TarInfo("lib")
        d.type = tarfile.DIRTYPE
        t.addfile(d)
    return out.getvalue()


ROOT_BYTES = ROOT_NOTICE.read_bytes()


@pytest.mark.parametrize(
    "path",
    [
        "package/dist/eval.js",
        "package/dist/respond.d.ts",
        "package/dist/generated/registry/cpf.js",
        "brasil_interface/_registry_cpf.py",
        "brasil_interface/_eval.py",
        "lib/brasil_interface/registry/cpf.rb",
        "lib/mix/tasks/brasil_interface.eval.ex",
        "src/Generated/CpfRegistry.php",
        "src/Generated/Readers.php",
        "lib/src/respond.dart",
    ],
)
def test_a_runner_module_is_test_only(path: str) -> None:
    assert is_test_only(path)


@pytest.mark.parametrize(
    "path",
    ["package/dist/cpf.js", "brasil_interface/_pins_cpf.py", "src/Generated/CpfPins.php", "lib/evaluate.rb"],
)
def test_a_library_module_is_not(path: str) -> None:
    assert not is_test_only(path)


def test_a_clean_archive_passes(tmp_path: Path) -> None:
    path = tmp_path / "a.tgz"
    path.write_bytes(tar({"package/dist/cpf.js": b"x", "package/NOTICE": ROOT_BYTES}))
    assert main([str(path)]) == 0


def test_a_nested_gem_archive_is_read(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "a.gem"
    path.write_bytes(tar({"metadata.gz": b"x", "data.tar.gz": tar({"lib/x/registry.rb": b"x"})}))
    assert main([str(path)]) == 1
    assert "lib/x/registry.rb" in capsys.readouterr().err


def test_a_wheel_is_read(tmp_path: Path) -> None:
    path = tmp_path / "a.whl"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("brasil_interface/", b"")
        z.writestr("brasil_interface/_registry.py", b"x")
    assert main([str(path)]) == 1


def test_an_empty_archive_fails(tmp_path: Path) -> None:
    path = tmp_path / "a.tgz"
    path.write_bytes(tar({}))
    assert main([str(path)]) == 1


def test_no_archive_is_usage() -> None:
    assert main([]) == 2


def test_a_pub_tree_on_stdin_is_read(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    tree = "Publishing x 0.1.0 to https://pub.dev:\n"
    tree += "├── lib\n│   ├── src\n│   │   ├── registry\n│   │   └── respond.dart (1 KB)\n│   └── cpf.dart (3 KB)\n"
    monkeypatch.setattr("sys.stdin", io.StringIO(tree))
    assert main(["-"]) == 1
    err = capsys.readouterr().err
    assert "packed: registry\n" in err
    assert "packed: respond.dart\n" in err


CBO_TABLE = b'["251205", "Economista"],\n'
BANK_TABLE = b'["00000208", "BRB - BCO DE BRASILIA S.A."],\n'


def test_a_package_with_the_cbo_table_needs_the_notice(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "a.tgz"
    path.write_bytes(tar({"package/dist/cboCbo.js": CBO_TABLE, "package/NOTICE": ROOT_BYTES}))
    assert main([str(path)]) == 1
    assert "holds the cbo table and no cbo.NOTICE.md" in capsys.readouterr().err


def test_a_package_with_the_cbo_table_and_its_notice_passes(tmp_path: Path) -> None:
    path = tmp_path / "a.tgz"
    path.write_bytes(
        tar({"package/dist/cboCbo.js": CBO_TABLE, "package/cbo.NOTICE.md": b"x", "package/NOTICE": ROOT_BYTES})
    )
    assert main([str(path)]) == 0


def test_a_package_with_the_bank_table_needs_the_banks_notice(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "a.tgz"
    path.write_bytes(tar({"package/dist/bankBanks.js": BANK_TABLE, "package/NOTICE": ROOT_BYTES}))
    assert main([str(path)]) == 1
    assert "holds the banks table and no banks.NOTICE.md" in capsys.readouterr().err


def test_a_package_with_the_bank_table_and_its_notice_passes(tmp_path: Path) -> None:
    path = tmp_path / "a.tgz"
    path.write_bytes(
        tar({"package/dist/bankBanks.js": BANK_TABLE, "package/banks.NOTICE.md": b"x", "package/NOTICE": ROOT_BYTES})
    )
    assert main([str(path)]) == 0


def test_the_notice_of_one_table_does_not_stand_for_the_other(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "a.tgz"
    both = {"package/dist/cboCbo.js": CBO_TABLE, "package/dist/bankBanks.js": BANK_TABLE, "package/NOTICE": ROOT_BYTES}
    path.write_bytes(tar({**both, "package/cbo.NOTICE.md": b"x"}))
    assert main([str(path)]) == 1
    err = capsys.readouterr().err
    assert "holds the banks table and no banks.NOTICE.md" in err
    assert "holds the cbo table" not in err


def test_a_package_without_the_cbo_table_needs_no_table_notice(tmp_path: Path) -> None:
    path = tmp_path / "a.tgz"
    path.write_bytes(tar({"package/dist/cpf.js": b'"251205" only, no title', "package/NOTICE": ROOT_BYTES}))
    assert main([str(path)]) == 0


def test_the_listing_names_a_cbo_table_file(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO("├── lib/src/generated/cbo_data.dart\n├── NOTICE\n"))
    assert main(["-"]) == 1
    assert "no cbo.NOTICE.md" in capsys.readouterr().err


def test_the_listing_names_a_bank_table_file(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO("├── lib/src/generated/bank_data.dart\n├── NOTICE\n"))
    assert main(["-"]) == 1
    assert "no banks.NOTICE.md" in capsys.readouterr().err


def test_a_nupkg_with_the_utf16_cbo_table_needs_the_notice(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    dll = "251205".encode("utf-16-le") + "Economista".encode("utf-16-le")
    path = tmp_path / "brasil.nupkg"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("lib/net8.0/BrasilInterface.dll", dll)
        z.writestr("NOTICE", ROOT_BYTES)
    assert main([str(path)]) == 1
    assert "holds the cbo table and no cbo.NOTICE.md" in capsys.readouterr().err
    with zipfile.ZipFile(path, "a") as z:
        z.writestr("cbo.NOTICE.md", "aviso")
    assert main([str(path)]) == 0


def test_a_package_without_the_root_notice_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "a.tgz"
    path.write_bytes(tar({"package/dist/cpf.js": b"x"}))
    assert main([str(path)]) == 1
    assert f"{path}: holds no NOTICE" in capsys.readouterr().err


def test_a_notice_that_is_not_the_root_notice_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "a.tgz"
    path.write_bytes(tar({"package/dist/cpf.js": b"x", "package/NOTICE": b"an old copy"}))
    assert main([str(path)]) == 1
    assert "its NOTICE is not equal to the root NOTICE" in capsys.readouterr().err


def test_a_listing_without_the_root_notice_fails(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO("├── lib/src/cpf.dart\n"))
    assert main(["-"]) == 1
    assert "-: holds no NOTICE\n" in capsys.readouterr().err


def test_the_decided_copy_duties_are_the_ones_in_the_spec() -> None:
    duties = copy_duties()
    assert len(duties) == 18
    assert {t for t, n in duties.items() if n == "notice"} == {"banks", "cbo"}
    assert {t for t, n in duties.items() if n == "credit"} == {
        "areaCodes",
        "cepRanges",
        "cfop",
        "cid10",
        "classTrib",
        "cnae",
        "cstIbsCbs",
        "legalNature",
        "municipalities",
        "pixKeyAreaCodes",
        "states",
    }


def test_a_table_without_a_copy_duty_stops_the_check(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "zip.json").write_text(json.dumps({"licence": "MIT"}), encoding="utf-8")
    monkeypatch.setattr("pack_check.DATA", tmp_path)
    with pytest.raises(SystemExit, match=r"zip\.json has no copyDuty\.needs"):
        copy_duties()


def test_a_notice_table_without_a_row_stops_the_check(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "zip.json").write_text(json.dumps({"copyDuty": {"needs": "notice", "reason": "r"}}), encoding="utf-8")
    (tmp_path / "zip.NOTICE.md").write_text("aviso", encoding="utf-8")
    notice = tmp_path / "NOTICE"
    notice.write_text("spec/data/zip.json", encoding="utf-8")
    monkeypatch.setattr("pack_check.DATA", tmp_path)
    monkeypatch.setattr("pack_check.ROOT_NOTICE", notice)
    with pytest.raises(SystemExit, match=r"zip\.json asks for its notice, and pack_check has no row"):
        notice_tables()


def test_a_credited_table_must_be_named_in_the_root_notice(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "zip.json").write_text(json.dumps({"copyDuty": {"needs": "credit", "reason": "r"}}), encoding="utf-8")
    notice = tmp_path / "NOTICE"
    notice.write_text("nothing here", encoding="utf-8")
    monkeypatch.setattr("pack_check.DATA", tmp_path)
    monkeypatch.setattr("pack_check.ROOT_NOTICE", notice)
    with pytest.raises(SystemExit, match=r"does not name spec/data/zip\.json"):
        notice_tables()


def test_a_pub_listing_with_no_tree_fails(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO("Resolving dependencies...\nPackage has 0 warnings.\n"))
    assert main(["-"]) == 1
    assert "-: empty archive\n" in capsys.readouterr().err
