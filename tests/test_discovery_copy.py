import os

from config_manager.models import ConfigRecord, ProgramConfigs
from config_manager.paths import DataPaths
from config_manager.services import ConfigService, search_for_popular_configs


def test_search_deduplicates_and_skips_broken_symlinks(workspace, reporter):
    _work, home = workspace
    (home / ".bashrc").write_text("x", encoding="utf-8")
    broken = home / ".broken"
    os.symlink(str(home / "missing-target"), broken)
    popular = {
        "bash": {"files": [".bashrc"], "paths": ["~", "~"]},
        "broken": {"files": [".broken"], "paths": ["~"]},
    }

    found = search_for_popular_configs(popular, reporter)

    assert [(g.name, g.paths) for g in found] == [
        ("bash", [str(home / ".bashrc")]),
        ("broken", []),
    ]
    assert any("broken symlink" in text for text in reporter.texts("warning"))


def test_copy_directory_config_recursively(workspace, reporter):
    work, home = workspace
    snippets = home / ".config" / "Code" / "User" / "snippets"
    (snippets / "nested").mkdir(parents=True)
    (snippets / "one.json").write_text("1", encoding="utf-8")
    (snippets / "nested" / "two.json").write_text("2", encoding="utf-8")
    paths = DataPaths.from_base(work)
    service = ConfigService(paths, reporter=reporter)
    service.ensure_workspace(lambda q, d: True)
    found = [
        ProgramConfigs("vscode", [snippets]),
    ]

    result = service.copy_configs(found)

    assert result.succeeded == 1
    copied = paths.config_dir / "vscode" / "snippets"
    assert (copied / "one.json").read_text(encoding="utf-8") == "1"
    assert (copied / "nested" / "two.json").read_text(encoding="utf-8") == "2"
    assert service.storage.read_config_records() == [
        ConfigRecord("vscode", str(snippets), "Configs/vscode/snippets")
    ]


def test_copy_avoids_name_collisions(workspace, reporter):
    work, home = workspace
    first = home / ".config" / "Cursor" / "User" / "settings.json"
    second = home / ".cursor" / "settings.json"
    first.parent.mkdir(parents=True)
    second.parent.mkdir(parents=True)
    first.write_text("first", encoding="utf-8")
    second.write_text("second", encoding="utf-8")
    popular = {
        "cursor": {
            "files": ["settings.json"],
            "paths": ["~/.config/Cursor/User", "~/.cursor"],
        }
    }
    paths = DataPaths.from_base(work)
    service = ConfigService(paths, reporter=reporter, popular=popular)
    service.ensure_workspace(lambda q, d: True)

    result = service.copy_configs(service.search())

    assert result.succeeded == 2
    records = service.storage.read_config_records()
    assert len(records) == 2
    copies = {paths.resolve(record.copy_path) for record in records}
    assert len(copies) == 2
    contents = {copy.read_text(encoding="utf-8") for copy in copies}
    assert contents == {"first", "second"}


def test_repeated_copy_updates_record_without_duplicates(workspace, reporter):
    work, home = workspace
    source = home / ".bashrc"
    source.write_text("one", encoding="utf-8")
    paths = DataPaths.from_base(work)
    popular = {"bash": {"files": [".bashrc"], "paths": ["~"]}}
    service = ConfigService(paths, reporter=reporter, popular=popular)
    service.ensure_workspace(lambda q, d: True)

    service.copy_configs(service.search())
    source.write_text("two", encoding="utf-8")
    service.copy_configs(service.search())

    records = service.storage.read_config_records()
    assert len(records) == 1
    copied = paths.resolve(records[0].copy_path)
    assert copied.read_text(encoding="utf-8") == "two"


def test_failed_copy_is_not_logged(workspace, reporter):
    work, home = workspace
    paths = DataPaths.from_base(work)
    service = ConfigService(paths, reporter=reporter)
    service.ensure_workspace(lambda q, d: True)

    result = service.copy_configs([ProgramConfigs("bash", [home / "missing"])])

    assert result.failed == 1
    assert service.storage.read_config_records() == []


def test_copy_symlinked_directory_is_supported(workspace, reporter):
    work, home = workspace
    real_dir = home / "real-snippets"
    real_dir.mkdir()
    (real_dir / "one.json").write_text("1", encoding="utf-8")
    link = home / "snippets"
    os.symlink(str(real_dir), link)
    paths = DataPaths.from_base(work)
    service = ConfigService(paths, reporter=reporter)
    service.ensure_workspace(lambda q, d: True)

    result = service.copy_configs([ProgramConfigs("vscode", [link])])

    assert result.succeeded == 1
    copied = paths.config_dir / "vscode" / "snippets"
    assert (copied / "one.json").read_text(encoding="utf-8") == "1"
