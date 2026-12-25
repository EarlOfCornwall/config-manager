import os

from conftest import ScriptedConfirm
from config_manager.models import ConfigRecord
from config_manager.paths import DataPaths
from config_manager.services import ConfigService


def add_record(paths, service, program, source, copy_path, content="saved"):
    copy = paths.resolve(copy_path)
    copy.parent.mkdir(parents=True, exist_ok=True)
    copy.write_text(content, encoding="utf-8")
    service.storage.append_config_record(ConfigRecord(program, str(source), copy_path))
    return copy


def test_partial_restore_keeps_unresolved_records(workspace, reporter):
    work, home = workspace
    paths = DataPaths.from_base(work)
    paths.config_dir.mkdir()
    paths.info_file.touch()
    service = ConfigService(paths, reporter=reporter)
    first_source = home / ".bashrc"
    second_source = home / ".zshrc"
    second_source.write_text("keep me", encoding="utf-8")
    first_copy = add_record(
        paths, service, "bash", first_source, "Configs/bash/.bashrc", "bash"
    )
    second_copy = add_record(
        paths, service, "zsh", second_source, "Configs/zsh/.zshrc", "zsh"
    )
    confirm = ScriptedConfirm([False, False])

    result = service.restore_configs(confirm)

    assert result.succeeded == 1
    assert result.skipped == 1
    assert first_source.read_text(encoding="utf-8") == "bash"
    assert not first_copy.exists()
    assert second_source.read_text(encoding="utf-8") == "keep me"
    assert second_copy.exists()
    assert service.storage.read_config_records() == [
        ConfigRecord("zsh", str(second_source), "Configs/zsh/.zshrc")
    ]
    assert "Overwrite?" in confirm.calls[0][0]
    assert confirm.calls[0][1] is False
    assert "clear" in confirm.calls[1][0]
    assert confirm.calls[1][1] is False


def test_missing_saved_copy_is_kept(workspace, reporter):
    work, home = workspace
    paths = DataPaths.from_base(work)
    paths.config_dir.mkdir()
    paths.info_file.touch()
    service = ConfigService(paths, reporter=reporter)
    source = home / ".bashrc"
    record = ConfigRecord("bash", str(source), "Configs/bash/.bashrc")
    service.storage.append_config_record(record)
    confirm = ScriptedConfirm([False])

    result = service.restore_configs(confirm)

    assert result.failed == 1
    assert not source.exists()
    assert service.storage.read_config_records() == [record]
    assert confirm.calls[0][1] is False


def test_restore_directory_and_create_parent(workspace, reporter):
    work, home = workspace
    paths = DataPaths.from_base(work)
    paths.config_dir.mkdir()
    paths.info_file.touch()
    service = ConfigService(paths, reporter=reporter)
    saved_dir = paths.config_dir / "vscode" / "snippets"
    (saved_dir / "nested").mkdir(parents=True)
    (saved_dir / "nested" / "one.json").write_text("1", encoding="utf-8")
    source = home / ".config" / "Code" / "User" / "snippets"
    service.storage.append_config_record(
        ConfigRecord("vscode", str(source), "Configs/vscode/snippets")
    )

    result = service.restore_configs(ScriptedConfirm([]))

    assert result.succeeded == 1
    assert (source / "nested" / "one.json").read_text(encoding="utf-8") == "1"
    assert not saved_dir.exists()
    assert service.storage.read_config_records() == []


def test_restore_overwrites_existing_directory_and_broken_symlink(workspace, reporter):
    work, home = workspace
    paths = DataPaths.from_base(work)
    paths.config_dir.mkdir()
    paths.info_file.touch()
    service = ConfigService(paths, reporter=reporter)
    source = home / "settings"
    source.mkdir()
    (source / "old.txt").write_text("old", encoding="utf-8")
    copy_path = add_record(
        paths, service, "app", source, "Configs/app/settings", content="saved"
    )
    # Saved config is a directory in this case.
    copy_path.unlink()
    copy_path.mkdir()
    (copy_path / "new.txt").write_text("new", encoding="utf-8")

    result = service.restore_configs(ScriptedConfirm([True]))

    assert result.succeeded == 1
    assert (source / "new.txt").read_text(encoding="utf-8") == "new"
    assert not (source / "old.txt").exists()
    assert not copy_path.exists()


def test_failed_move_keeps_record(workspace, reporter, monkeypatch):
    work, home = workspace
    paths = DataPaths.from_base(work)
    paths.config_dir.mkdir()
    paths.info_file.touch()
    service = ConfigService(paths, reporter=reporter)
    source = home / ".bashrc"
    copy_path = add_record(
        paths, service, "bash", source, "Configs/bash/.bashrc", "saved"
    )

    def fail_move(*args, **kwargs):
        raise OSError("cross-device failure")

    monkeypatch.setattr("shutil.move", fail_move)
    result = service.restore_configs(ScriptedConfirm([False]))

    assert result.failed == 1
    assert copy_path.exists()
    assert service.storage.read_config_records() == [
        ConfigRecord("bash", str(source), "Configs/bash/.bashrc")
    ]


def test_explicit_clear_after_skips_removes_records(workspace, reporter):
    work, home = workspace
    paths = DataPaths.from_base(work)
    paths.config_dir.mkdir()
    paths.info_file.touch()
    service = ConfigService(paths, reporter=reporter)
    source = home / ".bashrc"
    source.write_text("current", encoding="utf-8")
    copy_path = add_record(
        paths, service, "bash", source, "Configs/bash/.bashrc", "saved"
    )

    result = service.restore_configs(ScriptedConfirm([False, True]))

    assert result.skipped == 1
    assert source.read_text(encoding="utf-8") == "current"
    assert copy_path.exists()
    assert service.storage.read_config_records() == []
