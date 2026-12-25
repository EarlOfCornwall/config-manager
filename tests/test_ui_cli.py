import io

import pytest

from config_manager.cli import run
from config_manager.models import OperationResult, ProgramConfigs, Statistics, WorkspaceState
from config_manager.paths import DataPaths
from config_manager.ui import PlainUI, RICH_AVAILABLE, create_ui


def feed_inputs(monkeypatch, values):
    iterator = iter(values)
    prompts = []

    def fake_input(prompt=""):
        prompts.append(prompt)
        return next(iterator)

    monkeypatch.setattr("builtins.input", fake_input)
    return prompts


def test_plain_cli_creates_workspace_and_exits(workspace, monkeypatch, capsys):
    work, _home = workspace
    data_dir = work / "data"
    feed_inputs(monkeypatch, ["", "", "", "5"])

    code = run(["--plain", "--data-dir", str(data_dir)])

    assert code == 0
    assert (data_dir / "Configs").is_dir()
    assert (data_dir / "info.csv").is_file()
    assert (data_dir / "symlink.csv").is_file()
    assert not (work / "Configs").exists()
    output = capsys.readouterr().out
    assert "Config manager" in output
    assert "Goodbye." in output


def test_plain_cli_copy_flow(workspace, monkeypatch, capsys):
    work, home = workspace
    (home / ".bashrc").write_text("export TEST=1\n", encoding="utf-8")
    data_dir = work / "data"
    feed_inputs(monkeypatch, ["", "", "", "1", "", "5"])

    code = run(["--plain", "--data-dir", str(data_dir)])

    assert code == 0
    copied = data_dir / "Configs" / "bash" / ".bashrc"
    assert copied.read_text(encoding="utf-8") == "export TEST=1\n"
    assert '"bash"' in (data_dir / "info.csv").read_text(encoding="utf-8")
    output = capsys.readouterr().out
    assert "Copied" in output
    assert "done 1" in output or "1 done" in output


def test_cli_handles_eof_gracefully(workspace, monkeypatch, capsys):
    work, _home = workspace

    def eof_input(prompt=""):
        raise EOFError

    monkeypatch.setattr("builtins.input", eof_input)
    code = run(["--plain", "--data-dir", str(work / "data")])

    assert code == 0
    assert "Goodbye." in capsys.readouterr().out


def test_create_ui_plain_and_no_color(workspace, monkeypatch):
    monkeypatch.setenv("NO_COLOR", "1")
    assert isinstance(create_ui(), PlainUI)
    assert isinstance(create_ui(plain=True), PlainUI)


@pytest.mark.skipif(not RICH_AVAILABLE, reason="rich is not installed")
def test_rich_ui_renders_panels_tables_and_results():
    from rich.console import Console

    from config_manager.ui import RichUI

    stream = io.StringIO()
    console = Console(file=stream, width=100, force_terminal=False, color_system=None)
    ui = RichUI(console=console, interactive=False)
    ui.base_dir = "/tmp/data"

    ui.show_menu(WorkspaceState(True, False, True))
    ui.show_found(
        [
            ProgramConfigs("bash", [DataPaths.from_base("/").base_dir / "home" / ".bashrc"]),
            ProgramConfigs("missing", []),
        ]
    )
    ui.show_statistics(Statistics(WorkspaceState(True, True, True), 3, 2, 1))
    ui.show_result("Copy", OperationResult(succeeded=2, skipped=1, failed=0))
    ui.info("hello")
    ui.success("copied")
    ui.warning("careful")
    ui.error("failed")

    output = stream.getvalue()
    assert "Config Manager" in output
    assert "Storage" in output
    assert "Search and copy configs" in output
    assert "Found configuration files" in output
    assert "Statistics" in output
    assert "done 2" in output
    assert "hello" in output
    assert "copied" in output
    assert "careful" in output
    assert "failed" in output
