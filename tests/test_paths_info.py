import os
from pathlib import Path

from config_manager.services import search_for_popular_configs
from paths_info import POPULAR_CONFIGS


def test_all_presets_are_well_formed():
    assert POPULAR_CONFIGS
    for name, info in POPULAR_CONFIGS.items():
        assert isinstance(name, str) and name
        assert set(info) == {"files", "paths"}
        assert info["files"] and info["paths"]
        assert all(isinstance(value, str) and value for value in info["files"])
        assert all(isinstance(value, str) and value for value in info["paths"])
        assert all(not os.path.isabs(value) for value in info["files"])


def test_common_presets_are_discovered(workspace):
    _work, home = workspace
    samples = {
        "fish": ".config/fish/config.fish",
        "starship": ".config/starship.toml",
        "tmux": ".tmux.conf",
        "ssh": ".ssh/config",
        "neovim": ".config/nvim/init.lua",
        "helix": ".config/helix/config.toml",
        "alacritty": ".config/alacritty/alacritty.toml",
        "wezterm": ".wezterm.lua",
        "ghostty": ".config/ghostty/config",
        "zellij": ".config/zellij/config.kdl",
        "zed": ".config/zed/settings.json",
        "npm": ".npmrc",
        "pip": ".config/pip/pip.conf",
        "gh": ".config/gh/config.yml",
        "lazygit": ".config/lazygit/config.yml",
        "btop": ".config/btop/btop.conf",
        "bat": ".config/bat/config",
        "mpv": ".config/mpv/mpv.conf",
        "ranger": ".config/ranger/rc.conf",
    }
    for relative_path in samples.values():
        target = home / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("test", encoding="utf-8")

    found = {
        group.name: {os.path.normpath(str(path)) for path in group.paths}
        for group in search_for_popular_configs()
    }

    for program, relative_path in samples.items():
        expected = os.path.normpath(str(Path(home) / relative_path))
        assert expected in found[program]
