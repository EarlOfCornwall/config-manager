import os
import stat

from conftest import ScriptedConfirm
from config_manager.models import ConfigRecord, ProgramConfigs, SymlinkRecord
from config_manager.paths import DataPaths
from config_manager.services import ConfigService


def mode(path):
    return stat.S_IMODE(os.stat(path).st_mode)


def test_workspace_dirs_and_logs_are_private(workspace, reporter):
    work, _home = workspace
    paths = DataPaths.from_base(work)
    service = ConfigService(paths, reporter=reporter)

    service.ensure_workspace(lambda question, default: True)

    assert mode(paths.config_dir) == 0o700
    assert mode(paths.info_file) == 0o600
    assert mode(paths.symlinks_file) == 0o600


def test_existing_loose_permissions_are_hardened(workspace, reporter):
    work, _home = workspace
    paths = DataPaths.from_base(work)
    paths.config_dir.mkdir()
    program_dir = paths.config_dir / "bash"
    program_dir.mkdir()
    paths.info_file.touch()
    paths.symlinks_file.touch()
    os.chmod(paths.config_dir, 0o755)
    os.chmod(program_dir, 0o755)
    os.chmod(paths.info_file, 0o644)
    os.chmod(paths.symlinks_file, 0o644)
    service = ConfigService(paths, reporter=reporter)

    service.ensure_workspace(lambda question, default: False)

    assert mode(paths.config_dir) == 0o700
    assert mode(program_dir) == 0o700
    assert mode(paths.info_file) == 0o600
    assert mode(paths.symlinks_file) == 0o600


def test_copy_and_restore_preserve_config_file_permissions(workspace, reporter):
    work, home = workspace
    source = home / ".bashrc"
    source.write_text("secret", encoding="utf-8")
    os.chmod(source, 0o640)
    paths = DataPaths.from_base(work)
    service = ConfigService(paths, reporter=reporter)
    service.ensure_workspace(lambda question, default: True)

    result = service.copy_configs([ProgramConfigs("bash", [source])])

    assert result.succeeded == 1
    copied = paths.config_dir / "bash" / ".bashrc"
    assert mode(copied) == 0o640
    assert mode(paths.config_dir / "bash") == 0o700
    source.unlink()
    restore = service.restore_configs(ScriptedConfirm([]))
    assert restore.succeeded == 1
    assert mode(source) == 0o640


def test_copy_directory_preserves_nested_permissions(workspace, reporter):
    work, home = workspace
    snippets = home / "snippets"
    nested = snippets / "nested"
    nested.mkdir(parents=True)
    (snippets / "one.json").write_text("1", encoding="utf-8")
    (nested / "two.json").write_text("2", encoding="utf-8")
    os.chmod(snippets, 0o750)
    os.chmod(snippets / "one.json", 0o600)
    os.chmod(nested, 0o751)
    os.chmod(nested / "two.json", 0o640)
    paths = DataPaths.from_base(work)
    service = ConfigService(paths, reporter=reporter)
    service.ensure_workspace(lambda question, default: True)

    result = service.copy_configs([ProgramConfigs("vscode", [snippets])])

    assert result.succeeded == 1
    copied = paths.config_dir / "vscode" / "snippets"
    assert mode(copied) == 0o750
    assert mode(copied / "one.json") == 0o600
    assert mode(copied / "nested") == 0o751
    assert mode(copied / "nested" / "two.json") == 0o640
    assert mode(paths.config_dir / "vscode") == 0o700


def test_backup_preserves_source_permissions(workspace, reporter):
    work, home = workspace
    paths = DataPaths.from_base(work)
    paths.config_dir.mkdir()
    paths.info_file.touch()
    paths.symlinks_file.touch()
    source = home / ".bashrc"
    source.write_text("original", encoding="utf-8")
    os.chmod(source, 0o600)
    copied = paths.config_dir / "bash" / ".bashrc"
    copied.parent.mkdir(parents=True)
    copied.write_text("saved", encoding="utf-8")
    service = ConfigService(paths, reporter=reporter)
    service.storage.append_config_record(
        ConfigRecord("bash", str(source), "Configs/bash/.bashrc")
    )

    result = service.deploy_symlinks(ScriptedConfirm([True, True]))

    assert result.succeeded == 1
    backup = home / ".bashrc.backup"
    assert mode(backup) == 0o600


def test_csv_append_keeps_private_mode_and_refuses_symlink(workspace, reporter):
    work, _home = workspace
    paths = DataPaths.from_base(work)
    paths.symlinks_file.touch()
    os.chmod(paths.symlinks_file, 0o644)
    storage = ConfigService(paths, reporter=reporter).storage

    storage.append_symlink_record(
        SymlinkRecord("bash", "Configs/bash/.bashrc", "/home/u/.bashrc", "No backup")
    )
    assert mode(paths.symlinks_file) == 0o600

    target = work / "target.txt"
    target.write_text("keep", encoding="utf-8")
    paths.symlinks_file.unlink()
    os.symlink(str(target), paths.symlinks_file)
    try:
        storage.append_symlink_record(
            SymlinkRecord(
                "bash", "Configs/bash/.bashrc", "/home/u/.bashrc", "No backup"
            )
        )
        raise AssertionError("append through symlink should fail")
    except OSError:
        pass
    assert target.read_text(encoding="utf-8") == "keep"
