# Python Config Manager

A small CLI/TUI tool for backing up dotfiles, deploying them as symlinks to a
central `Configs/` folder, and restoring them back safely.

## Requirements

- Python 3.10+
- `rich` (optional, but recommended for the styled interface)

Install dependencies:

```bash
pip install -r requirements.txt
```

For development and tests:

```bash
pip install -r requirements-dev.txt
```

## Quick Start

```bash
python main.py
```

Useful options:

```bash
python main.py --data-dir ~/my-config-backups
python main.py --plain
```

- `--data-dir` — store `Configs/`, `info.csv` and `symlink.csv` in the given
  directory. The default is the current working directory, matching the old
  behavior.
- `--plain` — disable the Rich interface.
- The Rich interface is also disabled automatically when `NO_COLOR` is set,
  stdout is not a terminal, or `rich` is not installed.

On first run the program offers to create:

1. `Configs/` for saved configs
2. `info.csv` for records of copied configs
3. `symlink.csv` for records of deployed symlinks

All yes/no prompts show their default explicitly (`[Y/n]` or `[y/N]`). Empty
input uses that default; destructive actions default to **no**.

## Supported Programs

Config files are discovered from `paths_info.py`:

- **Shells and prompts** — bash (`.bashrc`, `.bash_profile`, `.bash_aliases`),
  zsh (`.zshrc`, `.zprofile`, `.zshenv`), fish (`config.fish`),
  starship (`starship.toml`)
- **Editors and IDEs** — vim (`.vimrc`, `.gvimrc`),
  neovim (`init.lua`, `init.vim`), helix (`config.toml`, `languages.toml`),
  vscode (`settings.json`, `keybindings.json`, `snippets/`, `tasks.json`,
  `launch.json`), cursor (`settings.json`, `keybindings.json`,
  `cli-config.json`, `mcp.json`, `cli.json`),
  zed (`settings.json`, `keymap.json`),
  opencode (`opencode.json`, `tui.json`, `opencode.jsonc`)
- **Terminals and multiplexers** — kitty (`kitty.conf`),
  alacritty (`alacritty.toml`, `alacritty.yml`),
  wezterm (`.wezterm.lua`, `wezterm.lua`), ghostty (`config`),
  tmux (`.tmux.conf`, `tmux.conf`), zellij (`config.kdl`)
- **CLI tools and utilities** — git (`.gitconfig`, `.gitignore_global`),
  ssh (`config`), npm (`.npmrc`), pip (`pip.conf`),
  gh (`config.yml`), lazygit (`config.yml`), btop (`btop.conf`),
  bat (`config`), mpv (`mpv.conf`, `input.conf`),
  ranger (`rc.conf`, `rifle.conf`), lmstudio-mcp (`mcp.json`)

To add more programs, edit `paths_info.py`. Discovered paths are deduplicated,
broken symlinks are skipped with a warning, and directories are copied
recursively.

> Backups can contain sensitive settings or tokens (for example `.npmrc`,
> `pip.conf` or `.ssh/config`). Keep `Configs/` and the CSV logs private.

## How It Works

1. **Search and copy** — finds existing config files/directories and copies
   them atomically to `Configs/<program>/`. If two sources have the same
   filename, the later one gets a deterministic `__<hash>` suffix instead of
   overwriting an existing backup. Only successful copies are written to
   `info.csv`; repeated copies update the existing record.
2. **Deploy symlinks** — replaces originals with symlinks pointing to the
   saved copies. Before deletion, the original is copied to
   `<source>.backup` (or `<source>.backup.1`, `.2`, … if a backup already
   exists). If creating the symlink fails, the backup is restored
   automatically. Successful operations are logged to `symlink.csv`.
3. **Return configs** — moves saved copies back to their original locations,
   creating missing parent directories when needed. Only successfully restored
   entries are removed from `info.csv`; skipped or failed entries remain.
   Clearing unresolved records requires an explicit confirmation.
4. **Check statistics** — shows counts for `Configs/`, `info.csv` and
   `symlink.csv`. Malformed CSV rows are skipped with a warning.

## Permissions

- `Configs/` and `Configs/<program>/` are created with mode `0700`.
- `info.csv` and `symlink.csv` are created/updated with mode `0600`.
- Existing app-owned directories and log files are tightened to those modes on
  startup (symlinks are skipped with a warning instead of following them).
- Copied config files/directories and deployment backups preserve the original
  source permissions via `copy2`/`copytree`.
- Appending to `symlink.csv`/`info.csv` refuses to follow a symlink.
- Temporary files used for atomic writes are created with private permissions;
  log rewrites are atomic.

Existing legacy data is compatible: `Configs/<program>/<file>`, `info.csv`
(`program,source_path,copy_path`) and `symlink.csv`
(`program,config_path,symlink_path,backup_path`) keep the same CSV schema and
quoting.

## Project Structure

```
config-manager/
├── main.py                      # Entry point
├── paths_info.py                # Config paths to scan
├── config_manager/
│   ├── cli.py                   # Menu loop and CLI arguments
│   ├── models.py                # Data classes
│   ├── paths.py                 # Data directory layout
│   ├── permissions.py           # Private permissions and safe file open
│   ├── prompts.py               # Yes/no parsing
│   ├── reporter.py              # Reporter protocol
│   ├── services.py              # Search, copy, symlink, restore logic
│   ├── storage.py               # CSV reading/writing and atomic updates
│   ├── ui.py                    # Plain and Rich interfaces
│   └── __init__.py
├── tests/                       # pytest regression suite
├── requirements.txt             # Runtime dependency (rich)
├── requirements-dev.txt         # Runtime + pytest
├── Configs/                     # Saved configs (created at runtime)
├── info.csv                     # Log of copied configs (created at runtime)
└── symlink.csv                  # Log of deployed symlinks (created at runtime)
```

## Tests

```bash
python -m pytest -q
```

The test suite covers config discovery, directory copying, name collisions,
confirmations, malformed CSV handling, symlink rollback, backup naming,
partial restore, permissions preservation and hardening, CLI flows and Rich
rendering.
