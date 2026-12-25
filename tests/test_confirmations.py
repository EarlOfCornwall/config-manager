import pytest

from config_manager.prompts import parse_yes_no
from config_manager.ui import PlainUI


@pytest.mark.parametrize(
    ("answer", "default", "expected"),
    [
        ("", True, True),
        ("", False, False),
        ("y", False, True),
        ("yes", False, True),
        ("Y", False, True),
        ("да", False, True),
        ("n", True, False),
        ("no", True, False),
        ("NO", True, False),
        ("нет", True, False),
        ("maybe", False, None),
        ("  ", True, True),
    ],
)
def test_parse_yes_no(answer, default, expected):
    assert parse_yes_no(answer, default) is expected


def test_ui_reasks_on_invalid_answer(monkeypatch, capsys):
    answers = iter(["hmm", "yes"])
    prompts = []

    def fake_input(prompt):
        prompts.append(prompt)
        return next(answers)

    monkeypatch.setattr("builtins.input", fake_input)
    ui = PlainUI()

    assert ui.confirm("Continue?", default=False) is True
    assert len(prompts) == 2
    assert "[y/N]" in prompts[0]
    assert "Please answer" in capsys.readouterr().out
