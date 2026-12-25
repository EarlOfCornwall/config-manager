import os

import main


def test_deploy_symlink_creates_backup_and_logs(workspace, monkeypatch):
    work, home = workspace
    source = home / ".bashrc"
    source.write_text("original", encoding="utf-8")
    copied = work / "Configs" / "bash" / ".bashrc"
    copied.parent.mkdir(parents=True)
    copied.write_text("saved", encoding="utf-8")
    (work / main.CONFIG_FOLDER).mkdir(exist_ok=True)
    (work / main.INFO_FILE).touch()
    (work / main.SYMLINKS_FILE).touch()
    main.log_into_file("bash", str(source), "Configs/bash/.bashrc")
    monkeypatch.setattr(main, "clear", lambda: None)
    monkeypatch.setattr(main, "pause", lambda *a, **k: None)
    answers = iter(["y", "y"])
    monkeypatch.setattr("builtins.input", lambda *a, **k: next(answers))

    main.turn_source_configs_to_symlink(
        config_dir=True, info_file=True, symlink_info_file=True
    )

    assert os.path.islink(source)
    assert os.readlink(source) == str(copied.resolve())
    backup = home / ".bashrc.backup"
    assert backup.read_text(encoding="utf-8") == "original"
    rows = main.read_info_file(main.SYMLINKS_FILE)
    assert rows == [["bash", "Configs/bash/.bashrc", str(source), str(backup)]]


def test_return_config_restores_file_and_clears_info(workspace, monkeypatch):
    work, home = workspace
    source = home / ".bashrc"
    copied = work / "Configs" / "bash" / ".bashrc"
    copied.parent.mkdir(parents=True)
    copied.write_text("saved", encoding="utf-8")
    os.symlink(str(copied.resolve()), source)
    (work / main.INFO_FILE).touch()
    main.log_into_file("bash", str(source), "Configs/bash/.bashrc")
    monkeypatch.setattr(main, "clear", lambda: None)
    monkeypatch.setattr(main, "pause", lambda *a, **k: None)
    answers = iter(["y", "y"])
    monkeypatch.setattr("builtins.input", lambda *a, **k: next(answers))

    main.return_from_config_dir(config_dir=True, info_file=True)

    assert source.is_file() and not source.is_symlink()
    assert source.read_text(encoding="utf-8") == "saved"
    assert not copied.exists()
    assert main.read_info_file(main.INFO_FILE) == []
