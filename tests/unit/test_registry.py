import datetime as dt
from pathlib import Path

import pytest

from lexroute import cli, io, registry
from lexroute.schemas import RegistryRow, csv_columns

C0 = Path(__file__).resolve().parents[2] / "configs" / "c0.yaml"


def _row(**kw) -> RegistryRow:
    base = dict(
        run_id="C2_m0_20261103_abcdef0",
        condition="C2",
        split="m0",
        step="P3.9",
        code_tag="abcdef0",
        config_path="configs/c2.yaml",
        config_sha256="0" * 64,
        corpus_version="v0",
        questions_version="v0",
        index_version="v0",
        generator="stub",
        generator_version="stub-v1",
        hardware="cpu",
        started="2026-11-03T00:00:00Z",
        status="running",
    )
    return RegistryRow(**{**base, **kw})


def test_make_run_id():
    assert (
        registry.make_run_id("C3", "m0", dt.date(2026, 11, 10), "a1b2c3d4e5")
        == "C3_m0_20261110_a1b2c3d"
    )


def test_new_run_id_adds_suffix_only_on_collision(tmp_path):
    p = registry.init(tmp_path / "registry.csv")
    day = dt.date(2026, 11, 3)
    assert registry.new_run_id(p, "C2", "m0", day, "abcdef0") == "C2_m0_20261103_abcdef0"
    registry.add_run(p, _row())
    assert registry.new_run_id(p, "C2", "m0", day, "abcdef0") == "C2_m0_20261103_abcdef0_2"
    registry.add_run(p, _row(run_id="C2_m0_20261103_abcdef0_2"))
    assert registry.new_run_id(p, "C2", "m0", day, "abcdef0") == "C2_m0_20261103_abcdef0_3"
    assert registry.new_run_id(p, "C3", "m0", day, "abcdef0") == "C3_m0_20261103_abcdef0"


def test_init_writes_header_and_refuses_existing(tmp_path):
    p = registry.init(tmp_path / "runs" / "registry.csv")
    assert p.read_text(encoding="utf-8") == ",".join(csv_columns(RegistryRow)) + "\n"
    assert registry.read(p) == []
    with pytest.raises(FileExistsError):
        registry.init(p)


def test_add_then_update(tmp_path):
    p = registry.init(tmp_path / "registry.csv")
    registry.add_run(p, _row())
    registry.add_run(p, _row(run_id="C3_m0_20261103_abcdef0", condition="C3"))
    done = registry.update_status(p, "C2_m0_20261103_abcdef0", "done", n_questions=10, notes="ok")
    assert done.status == "done" and done.finished and done.n_questions == 10
    rows = registry.read(p)
    assert [r.status for r in rows] == ["done", "running"]  # order kept, other row untouched
    assert registry.get(p, "C3_m0_20261103_abcdef0").condition == "C3"
    assert not list(tmp_path.glob(".registry-*"))  # temp file cleaned up


def test_running_status_does_not_stamp_finished(tmp_path):
    p = registry.init(tmp_path / "registry.csv")
    registry.add_run(p, _row(status="planned"))
    assert registry.update_status(p, _row().run_id, "running").finished is None


def test_duplicate_and_finished_rows_refused(tmp_path):
    p = registry.init(tmp_path / "registry.csv")
    registry.add_run(p, _row())
    with pytest.raises(ValueError, match="already registered"):
        registry.add_run(p, _row())
    with pytest.raises(ValueError, match="planned or running"):
        registry.add_run(p, _row(run_id="x", status="done"))


def test_unknown_run(tmp_path):
    p = registry.init(tmp_path / "registry.csv")
    with pytest.raises(KeyError):
        registry.update_status(p, "nope", "done")
    with pytest.raises(KeyError):
        registry.get(p, "nope")


def test_dummy_run_writes_a_complete_row(tmp_path):
    p = registry.init(tmp_path / "registry.csv")
    row = registry.add_dummy_run(p, config_path=C0)
    assert row.status == "done" and row.step == "P0.3" and row.notes == "dummy"
    data = io.to_dict(registry.read(p)[0])
    empty = [k for k, v in data.items() if v in (None, "")]
    assert empty == [], f"incomplete dummy row: {empty}"
    assert row.config_sha256 != io.sha256_bytes(b"")  # read from configs/c0.yaml


def test_dummy_without_config_still_complete(tmp_path):
    p = registry.init(tmp_path / "registry.csv")
    row = registry.add_dummy_run(p, config_path=tmp_path / "missing.yaml")
    assert row.config_sha256 == io.sha256_bytes(b"")


def test_git_commit_and_hardware_fallbacks(monkeypatch):
    def boom(*a, **k):
        raise OSError("no binary")

    monkeypatch.setattr(registry.subprocess, "run", boom)
    assert registry.git_commit() == registry.UNKNOWN_COMMIT
    assert registry.detect_hardware() == "cpu"


def test_hardware_reads_gpu_name(monkeypatch):
    class Out:
        stdout = "NVIDIA RTX PRO 6000\n"

    monkeypatch.setattr(registry.subprocess, "run", lambda *a, **k: Out())
    assert registry.detect_hardware() == "NVIDIA RTX PRO 6000"


# CLI ------------------------------------------------------------------------


def test_cli_registry_init_and_dummy(tmp_path, capsys):
    p = tmp_path / "runs" / "registry.csv"
    assert cli.main(["registry", "init", "--path", str(p)]) == 0
    assert cli.main(["registry", "init", "--path", str(p)]) == 1
    assert "already exists" in capsys.readouterr().err
    assert cli.main(["registry", "init", "--path", str(p), "--dummy"]) == 0
    assert cli.main(["registry", "init", "--path", str(p), "--dummy"]) == 0
    first, second = (r.run_id for r in registry.read(p))
    # Same day, same commit: the second new run gets the _2 suffix.
    assert second == f"{first}_2"


def test_cli_registry_dummy_error_reported(tmp_path, monkeypatch, capsys):
    p = registry.init(tmp_path / "registry.csv")

    def boom(*a, **k):
        raise ValueError("run X is already registered")

    monkeypatch.setattr(registry, "add_dummy_run", boom)
    assert cli.main(["registry", "init", "--path", str(p), "--dummy"]) == 1
    assert "already registered" in capsys.readouterr().err


def test_cli_registry_init_dummy_on_new_file(tmp_path):
    p = tmp_path / "registry.csv"
    assert cli.main(["registry", "init", "--path", str(p), "--dummy"]) == 0
    assert registry.read(p)[0].status == "done"


def test_cli_registry_dry_run_writes_nothing(tmp_path, capsys):
    p = tmp_path / "registry.csv"
    assert cli.main(["registry", "init", "--path", str(p), "--dry-run", "--dummy"]) == 0
    assert "would create" in capsys.readouterr().out
    assert not p.exists()


def test_outside_a_checkout_the_pip_install_record_names_the_code(monkeypatch, tmp_path):
    """Colab runs from the Drive folder: the tag and commit come from pip's record."""
    import importlib.metadata as md
    import subprocess

    from lexroute import registry

    def no_git(*a, **kw):
        raise subprocess.CalledProcessError(128, "git")

    class Dist:
        def read_text(self, name):
            assert name == "direct_url.json"
            return (
                '{"url": "https://TOKEN@github.com/x/y", "vcs_info": {"vcs": "git", '
                '"requested_revision": "m0-p3.9", "commit_id": "abcdef1234567890"}}'
            )

    monkeypatch.setattr(subprocess, "run", no_git)
    monkeypatch.setattr(md, "distribution", lambda name: Dist())
    assert registry.git_commit() == "abcdef1"
    assert registry.code_tag() == "m0-p3.9"
    assert "TOKEN" not in str(registry.installed_vcs())


def test_with_no_git_and_no_record_the_commit_is_unknown(monkeypatch):
    import importlib.metadata as md
    import subprocess

    from lexroute import registry

    def no_git(*a, **kw):
        raise OSError("no git")

    def missing(name):
        raise md.PackageNotFoundError(name)

    monkeypatch.setattr(subprocess, "run", no_git)
    monkeypatch.setattr(md, "distribution", missing)
    assert registry.git_commit() == "0000000" and registry.code_tag() == "0000000"


def test_a_dirty_checkout_is_named_in_the_code_tag(monkeypatch):
    """Tracked files with uncommitted changes: the row's code_tag says `-dirty`, so edited
    code is never passed off as a tag's."""
    import subprocess

    def fake_git(dirty):
        def run(cmd, **kw):
            out = {"describe": "m0-x\n", "rev-parse": "abc1234\n",
                   "status": " M src/lexroute/x.py\n" if dirty else ""}[cmd[1]]  # fmt: skip
            return subprocess.CompletedProcess(cmd, 0, stdout=out, stderr="")

        return run

    monkeypatch.setattr(subprocess, "run", fake_git(dirty=False))
    assert registry.git_dirty() is False and registry.code_tag() == "m0-x"
    monkeypatch.setattr(subprocess, "run", fake_git(dirty=True))
    assert registry.git_dirty() is True and registry.code_tag() == "m0-x-dirty"


def test_outside_a_checkout_nothing_is_dirty(monkeypatch):
    import subprocess

    def no_git(cmd, **kw):
        raise OSError("no git")

    monkeypatch.setattr(subprocess, "run", no_git)
    assert registry.git_dirty() is False
