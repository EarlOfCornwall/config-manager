from config_manager.paths import DataPaths
from config_manager.services import ConfigService, search_for_popular_configs
from config_manager.storage import ConfigStorage
from config_manager.models import ConfigRecord


def test_search_finds_existing_configs(workspace):
    _work, home = workspace
    (home / ".bashrc").write_text("bashrc", encoding="utf-8")
    (home / ".zshrc").write_text("zshrc", encoding="utf-8")
    popular = {
        "bash": {"files": [".bashrc"], "paths": ["~"]},
        "zsh": {"files": [".zshrc"], "paths": ["~"]},
        "missing": {"files": [".missing"], "paths": ["~"]},
    }

    found = search_for_popular_configs(popular)

    assert [(g.name, g.paths) for g in found] == [
        ("bash", [str(home / ".bashrc")]),
        ("zsh", [str(home / ".zshrc")]),
        ("missing", []),
    ]


def test_copy_configs_creates_layout_and_logs(workspace, reporter):
    work, home = workspace
    source = home / ".bashrc"
    source.write_text("export A=1\n", encoding="utf-8")
    paths = DataPaths.from_base(work)
    popular = {"bash": {"files": [".bashrc"], "paths": ["~"]}}
    service = ConfigService(paths, reporter=reporter, popular=popular)
    service.ensure_workspace(lambda q, d: True)

    found = service.search()
    result = service.copy_configs(found)

    assert result.succeeded == 1
    copied = paths.config_dir / "bash" / ".bashrc"
    assert copied.read_text(encoding="utf-8") == "export A=1\n"
    assert service.storage.read_config_records() == [
        ConfigRecord("bash", str(source), "Configs/bash/.bashrc")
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
    storage = ConfigStorage(DataPaths.from_base(work))

    assert storage.read_config_records() == [
        ConfigRecord("bash", "/home/user/.bashrc", "Configs/bash/.bashrc"),
        ConfigRecord("git", "/home/user/.gitconfig", "Configs/git/.gitconfig"),
    ]
