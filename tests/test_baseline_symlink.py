import os

from conftest import ScriptedConfirm
from config_manager.models import ConfigRecord
from config_manager.paths import DataPaths
from config_manager.services import ConfigService


def test_deploy_symlink_creates_backup_and_logs(workspace, reporter):
    work, home = workspace
    paths = DataPaths.from_base(work)
    paths.config_dir.mkdir()
    paths.info_file.touch()
    paths.symlinks_file.touch()
    source = home / ".bashrc"
    source.write_text("original", encoding="utf-8")
    copied = paths.config_dir / "bash" / ".bashrc"
    copied.parent.mkdir(parents=True)
    copied.write_text("saved", encoding="utf-8")
    service = ConfigService(paths, reporter=reporter)
    service.storage.append_config_record(
        ConfigRecord("bash", str(source), "Configs/bash/.bashrc")
    )
    confirm = ScriptedConfirm([True, True])

    service.deploy_symlinks(confirm)

    assert os.path.islink(source)
    assert os.readlink(source) == str(copied.resolve())
    backup = home / ".bashrc.backup"
    assert backup.read_text(encoding="utf-8") == "original"
    records = service.storage.read_symlink_records()
    assert len(records) == 1
    assert records[0].to_row() == [
        "bash",
        "Configs/bash/.bashrc",
        str(source),
        str(backup),
    ]


def test_return_config_restores_file_and_clears_info(workspace, reporter):
    work, home = workspace
    paths = DataPaths.from_base(work)
    paths.config_dir.mkdir()
    paths.info_file.touch()
    source = home / ".bashrc"
    copied = paths.config_dir / "bash" / ".bashrc"
    copied.parent.mkdir(parents=True)
    copied.write_text("saved", encoding="utf-8")
    os.symlink(str(copied.resolve()), source)
    service = ConfigService(paths, reporter=reporter)
    service.storage.append_config_record(
        ConfigRecord("bash", str(source), "Configs/bash/.bashrc")
    )

    service.restore_configs(ScriptedConfirm([True, True]))

    assert source.is_file() and not source.is_symlink()
    assert source.read_text(encoding="utf-8") == "saved"
    assert not copied.exists()
    assert service.storage.read_config_records() == []
