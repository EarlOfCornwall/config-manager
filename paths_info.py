POPULAR_CONFIGS = {
    "bash": {
        "files": [".bashrc", ".bash_profile", ".bash_aliases"],
        "paths": ["~"],
    },
    "zsh": {
        "files": [".zshrc", ".zprofile", ".zshenv"],
        "paths": ["~"],
    },
    "fish": {
        "files": ["config.fish"],
        "paths": ["~/.config/fish/"],
    },
    "starship": {
        "files": ["starship.toml"],
        "paths": ["~/.config/"],
    },
    "tmux": {
        "files": [".tmux.conf", "tmux.conf"],
        "paths": ["~", "~/.config/tmux/"],
    },
    "git": {
        "files": [".gitconfig", ".gitignore_global"],
        "paths": ["~", "~/.config", "~/.config/git/"],
    },
    "ssh": {
        "files": ["config"],
        "paths": ["~/.ssh/"],
    },
    "vim": {
        "files": [".vimrc", ".gvimrc"],
        "paths": ["~", "~/.config", "~/.config/vim/"],
    },
    "neovim": {
        "files": ["init.lua", "init.vim"],
        "paths": ["~/.config/nvim/"],
    },
    "helix": {
        "files": ["config.toml", "languages.toml"],
        "paths": ["~/.config/helix/"],
    },
    "kitty": {"files": ["kitty.conf"], "paths": ["~/.config/kitty/"]},
    "alacritty": {
        "files": ["alacritty.toml", "alacritty.yml"],
        "paths": ["~/.config/alacritty/"],
    },
    "wezterm": {
        "files": [".wezterm.lua", "wezterm.lua"],
        "paths": ["~", "~/.config/wezterm/"],
    },
    "ghostty": {
        "files": ["config"],
        "paths": ["~/.config/ghostty/"],
    },
    "zellij": {
        "files": ["config.kdl"],
        "paths": ["~/.config/zellij/"],
    },
    "vscode": {
        "files": [
            "settings.json",
            "keybindings.json",
            "snippets",
            "tasks.json",
            "launch.json",
        ],
        "paths": ["~/.config/Code/User/"],
    },
    "cursor": {
        "files": [
            "settings.json",
            "keybindings.json",
            "cli-config.json",
            "mcp.json",
            "cli.json",
        ],
        "paths": ["~/.config/Cursor/User/", "~/.cursor/", "~/.cursor/User/"],
    },
    "zed": {
        "files": ["settings.json", "keymap.json"],
        "paths": ["~/.config/zed/"],
    },
    "opencode": {
        "files": ["opencode.json", "tui.json", "opencode.jsonc"],
        "paths": ["~/.config/opencode/"],
    },
    "lmstudio-mcp": {"files": ["mcp.json"], "paths": ["~/.lmstudio/"]},
    "npm": {
        "files": [".npmrc"],
        "paths": ["~"],
    },
    "pip": {
        "files": ["pip.conf"],
        "paths": ["~/.config/pip/", "~/.pip/"],
    },
    "gh": {
        "files": ["config.yml"],
        "paths": ["~/.config/gh/"],
    },
    "lazygit": {
        "files": ["config.yml"],
        "paths": ["~/.config/lazygit/"],
    },
    "btop": {
        "files": ["btop.conf"],
        "paths": ["~/.config/btop/"],
    },
    "bat": {
        "files": ["config"],
        "paths": ["~/.config/bat/"],
    },
    "mpv": {
        "files": ["mpv.conf", "input.conf"],
        "paths": ["~/.config/mpv/"],
    },
    "ranger": {
        "files": ["rc.conf", "rifle.conf"],
        "paths": ["~/.config/ranger/"],
    },
}
