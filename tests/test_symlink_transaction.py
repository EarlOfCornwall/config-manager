import os

from conftest import ScriptedConfirm
from config_manager.models import ConfigRecord
from config_manager.paths import DataPaths
from config_manager.services import ConfigService


def setup_service(workspace, reporter, source_text="original", copy_text="saved"):
    work, home = workspace
    paths = DataPaths.from_base(work)
    paths.config_dir.mkdir()
    paths.info_file.touch()
    paths.symlinks_file.touch()
    source = home / ".bashrc"
    if source_text is not None:
        source.write_text(source_text, encoding="utf-8")
    copied = paths.config_dir / "bash" / ".bashrc"
    copied.parent.mkdir(parents=True)
    copied.write_text(copy_text, encoding="utf-8")
    service = ConfigService(paths, reporter=reporter)
    service.storage.append_config_record(
        ConfigRecord("bash", str(source), "Configs/bash/.bashrc")
    )
    return work, home, source, copied, paths, service


def test_existing_backup_is_not_overwritten(workspace, reporter):
    work, home, source, copied, paths, service = setup_service(workspace, reporter)
    old_backup = home / ".bashrc.backup"
    old_backup.write_text("older backup", encoding="utf-8")

    service.deploy_symlinks(ScriptedConfirm([True, True]))

    assert os.path.islink(source)
    assert old_backup.read_text(encoding="utf-8") == "older backup"
    new_backup = home / ".bashrc.backup.1"
    assert new_backup.read_text(encoding="utf-8") == "original"
    record = service.storage.read_symlink_records()[0]
    assert record.backup_path == str(new_backup)


def test_symlink_failure_restores_original(workspace, reporter, monkeypatch):
    work, home, source, copied, paths, service = setup_service(workspace, reporter)

    def fail_symlink(*args, **kwargs):
        raise OSError("symlink not permitted")

    monkeypatch.setattr(os, "symlink", fail_symlink)
    result = service.deploy_symlinks(ScriptedConfirm([True, True]))

    assert result.failed == 1
    assert source.is_file() and not source.is_symlink()
    assert source.read_text(encoding="utf-8") == "original"
    assert not (home / ".bashrc.backup").exists()
    assert service.storage.read_symlink_records() == []


def test_missing_copy_fails_before_prompt(workspace, reporter):
    work, home = workspace
    paths = DataPaths.from_base(work)
    paths.config_dir.mkdir()
    paths.info_file.touch()
    paths.symlinks_file.touch()
    source = home / ".bashrc"
    source.write_text("original", encoding="utf-8")
    service = ConfigService(paths, reporter=reporter)
    service.storage.append_config_record(
        ConfigRecord("bash", str(source), "Configs/bash/.bashrc")
    )
    confirm = ScriptedConfirm([True])

    result = service.deploy_symlinks(confirm)

    assert result.failed == 1
    assert len(confirm.calls) == 1
    assert confirm.calls[0][0] == "Continue anyway?"
    assert source.read_text(encoding="utf-8") == "original"
    assert not source.is_symlink()


def test_missing_parent_directory_fails(workspace, reporter):
    work, home = workspace
    paths = DataPaths.from_base(work)
    paths.config_dir.mkdir()
    paths.info_file.touch()
    paths.symlinks_file.touch()
    source = home / "missing-dir" / ".bashrc"
    copied = paths.config_dir / "bash" / ".bashrc"
    copied.parent.mkdir(parents=True)
    copied.write_text("saved", encoding="utf-8")
    service = ConfigService(paths, reporter=reporter)
    service.storage.append_config_record(
        ConfigRecord("bash", str(source), "Configs/bash/.bashrc")
    )
    confirm = ScriptedConfirm([])

    result = service.deploy_symlinks(confirm)

    assert result.failed == 1
    assert confirm.calls == []
    assert not source.exists()


def test_source_absent_creates_symlink_without_backup(workspace, reporter):
    work, home, source, copied, paths, service = setup_service(
        workspace, reporter, source_text=None
    )

    result = service.deploy_symlinks(ScriptedConfirm([True, True]))

    assert result.succeeded == 1
    assert os.path.islink(source)
    record = service.storage.read_symlink_records()[0]
    assert record.backup_path == "No backup"
    assert not (home / ".bashrc.backup").exists()


def test_log_failure_does_not_rollback_created_symlink(workspace, reporter, monkeypatch):
    work, home, source, copied, paths, service = setup_service(workspace, reporter)

    def fail_log(record):
        raise OSError("disk full")

    monkeypatch.setattr(service.storage, "append_symlink_record", fail_log)
    result = service.deploy_symlinks(ScriptedConfirm([True, True]))

    assert result.succeeded == 1
    assert os.path.islink(source)
    assert os.readlink(source) == str(copied.resolve())
    assert any("failed to write" in text for text in reporter.texts("warning"))


def test_already_deployed_symlink_is_skipped(workspace, reporter):
    work, home, source, copied, paths, service = setup_service(workspace, reporter)
    source.unlink()
    os.symlink(str(copied.resolve()), source)
    confirm = ScriptedConfirm([])

    result = service.deploy_symlinks(confirm)

    assert result.skipped == 1
    assert confirm.calls == []
    assert os.path.islink(source)
