import os
import sys
from pathlib import Path

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from config_manager.models import WorkspaceState  # noqa: E402


class RecordingReporter:
    def __init__(self) -> None:
        self.messages: list[tuple[str, str]] = []

    def info(self, message: str) -> None:
        self.messages.append(("info", message))

    def success(self, message: str) -> None:
        self.messages.append(("success", message))

    def warning(self, message: str) -> None:
        self.messages.append(("warning", message))

    def error(self, message: str) -> None:
        self.messages.append(("error", message))

    def texts(self, level: str | None = None) -> list[str]:
        return [m for lvl, m in self.messages if level is None or lvl == level]


class ScriptedConfirm:
    def __init__(self, answers: list[bool]) -> None:
        self.answers = iter(answers)
        self.calls: list[tuple[str, bool]] = []

    def __call__(self, question: str, default: bool = False) -> bool:
        self.calls.append((question, default))
        return next(self.answers)


class ScriptedUI(RecordingReporter):
    def clear(self) -> None:
        pass

    def pause(self, seconds: float = 0.0) -> None:
        pass

    def wait_for_enter(self) -> None:
        pass

    def show_menu(self, state: WorkspaceState) -> None:
        pass

    def ask_choice(self) -> str:
        return "5"

    def show_found(self, found) -> None:
        pass

    def show_statistics(self, stats) -> None:
        pass

    def show_result(self, title: str, result) -> None:
        pass


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.chdir(work)
    return work, home


@pytest.fixture
def reporter():
    return RecordingReporter()
