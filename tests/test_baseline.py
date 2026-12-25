import os

import main


def test_search_finds_existing_configs(workspace, monkeypatch):
    work, home = workspace
    (home / ".bashrc").write_text("bashrc", encoding="utf-8")
    (home / ".zshrc").write_text("zshrc", encoding="utf-8")
    monkeypatch.setattr(
        main,
        "POPULAR_CONFIGS",
        {
            "bash": {"files": [".bashrc"], "paths": ["~"]},
            "zsh": {"files": [".zshrc"], "paths": ["~"]},
            "missing": {"files": [".missing"], "paths": ["~"]},
        },
    )

    found = main.search_for_popular_configs()

    assert found == [
        ["bash", str(home / ".bashrc")],
        ["zsh", str(home / ".zshrc")],
        ["missing"],
    ]


def test_copy_configs_creates_layout_and_logs(workspace, monkeypatch):
    work, home = workspace
    source = home / ".bashrc"
    source.write_text("export A=1\n", encoding="utf-8")
    (work / main.CONFIG_FOLDER).mkdir()
    (work / main.INFO_FILE).touch()
    monkeypatch.setattr(
        main,
        "POPULAR_CONFIGS",
        {"bash": {"files": [".bashrc"], "paths": ["~"]}},
    )

    found = main.search_for_popular_configs()
    main.copying_confs(found, config_dir=True, info_file=True)

    copied = work / "Configs" / "bash" / ".bashrc"
    assert copied.read_text(encoding="utf-8") == "export A=1\n"
    assert main.read_info_file(main.INFO_FILE) == [
        ["bash", str(source), "Configs/bash/.bashrc"]
    ]


def test_read_info_file_deduplicates_rows(workspace):
    work, _ = workspace
    info = work / "info.csv"
    info.write_text(
        '"bash","/home/user/.bashrc","Configs/bash/.bashrc"\n'
        '"bash","/home/user/.bashrc","Configs/bash/.bashrc"\n'
        '"git","/home/user/.gitconfig","Configs/git/.gitconfig"\n',
        encoding="utf-8",
    )

    assert main.read_info_file(str(info)) == [
        ["bash", "/home/user/.bashrc", "Configs/bash/.bashrc"],
        ["git", "/home/user/.gitconfig", "Configs/git/.gitconfig"],
    ]
