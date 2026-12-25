import os

import pytest

from config_manager.models import ConfigRecord
from config_manager.paths import DataPaths
from config_manager.storage import ConfigStorage


def make_storage(work):
    return ConfigStorage(DataPaths.from_base(work))


def test_reader_skips_malformed_rows_and_warns(workspace, reporter):
    work, _ = workspace
    info = work / "info.csv"
    info.write_text(
        '"bash","/home/u/.bashrc","Configs/bash/.bashrc"\n'
        '"broken","only-two"\n'
        ',"/home/u/.zshrc","Configs/zsh/.zshrc"\n'
        '"bash","/home/u/.bashrc","Configs/bash/.bashrc"\n'
        '"git","/home/u/.gitconfig","Configs/git/.gitconfig"\n',
        encoding="utf-8",
    )

    records = make_storage(work).read_config_records(warn=reporter.warning)

    assert [record.to_row() for record in records] == [
        ["bash", "/home/u/.bashrc", "Configs/bash/.bashrc"],
        ["git", "/home/u/.gitconfig", "Configs/git/.gitconfig"],
    ]
    assert len(reporter.texts("warning")) == 2


def test_malformed_symlink_rows_are_skipped(workspace):
    work, _ = workspace
    (work / "symlink.csv").write_text(
        '"bash","Configs/bash/.bashrc","/home/u/.bashrc","/home/u/.bashrc.backup"\n'
        '"bad","row"\n',
        encoding="utf-8",
    )

    records = make_storage(work).read_symlink_records()

    assert len(records) == 1
    assert records[0].program == "bash"


def test_write_is_atomic_when_replace_fails(workspace, monkeypatch):
    work, _ = workspace
    info = work / "info.csv"
    info.write_text('"old","/a","Configs/a"\n', encoding="utf-8")
    storage = make_storage(work)

    def fail_replace(src, dst):
        raise OSError("disk full")

    monkeypatch.setattr(os, "replace", fail_replace)
    with pytest.raises(OSError):
        storage.write_config_records([ConfigRecord("new", "/b", "Configs/b")])

    assert info.read_text(encoding="utf-8") == '"old","/a","Configs/a"\n'
    leftovers = [p.name for p in work.iterdir() if p.name.endswith(".tmp")]
    assert leftovers == []


def test_deploy_ignores_extra_files_but_warns_about_missing_copies(workspace, reporter):
    from conftest import ScriptedConfirm
    from config_manager.services import ConfigService

    work, home = workspace
    paths = DataPaths.from_base(work)
    paths.config_dir.mkdir()
    paths.info_file.touch()
    service = ConfigService(paths, reporter=reporter)
    source = home / ".bashrc"
    source.write_text("x", encoding="utf-8")
    saved = paths.config_dir / "bash" / ".bashrc"
    saved.parent.mkdir()
    saved.write_text("x", encoding="utf-8")
    service.storage.write_config_records(
        [ConfigRecord("bash", str(source), "Configs/bash/.bashrc")]
    )
    (paths.config_dir / "extra.txt").write_text("extra", encoding="utf-8")

    confirm = ScriptedConfirm([True, True])
    result = service.deploy_symlinks(confirm)

    assert result.succeeded == 1
    assert not any("missing saved configs" in text for text in reporter.texts("warning"))


def test_deploy_missing_copy_requires_confirmation(workspace, reporter):
    from conftest import ScriptedConfirm
    from config_manager.services import ConfigService

    work, home = workspace
    paths = DataPaths.from_base(work)
    paths.config_dir.mkdir()
    paths.info_file.touch()
    service = ConfigService(paths, reporter=reporter)
    service.storage.write_config_records(
        [ConfigRecord("bash", str(home / ".bashrc"), "Configs/bash/.bashrc")]
    )

    confirm = ScriptedConfirm([False])
    result = service.deploy_symlinks(confirm)

    assert result.skipped == 1
    assert confirm.calls[0][1] is False
    assert any("missing saved configs" in text for text in reporter.texts("warning"))
