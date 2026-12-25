import os
import sys
import time

from .models import OperationResult, ProgramConfigs, Statistics, WorkspaceState
from .paths import CONFIG_FOLDER, INFO_FILE, SYMLINKS_FILE
from .prompts import parse_yes_no

RICH_AVAILABLE = False
try:  # pragma: no cover - exercised when rich is installed
    from rich.box import ROUNDED, SIMPLE
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    from rich.text import Text

    RICH_AVAILABLE = True
except ImportError:  # pragma: no cover - fallback for minimal installs
    pass


class PromptMixin:
    def confirm(self, question: str, default: bool = False) -> bool:
        suffix = "[Y/n]" if default else "[y/N]"
        while True:
            answer = input(f"{question} {suffix} ")
            parsed = parse_yes_no(answer, default)
            if parsed is not None:
                return parsed
            self.warning("Please answer 'yes' or 'no'.")


class PlainUI(PromptMixin):
    def __init__(self) -> None:
        self.interactive = bool(sys.stdin.isatty() and sys.stdout.isatty())
        self.base_dir = None

    def clear(self) -> None:
        if self.interactive:
            sys.stdout.write("\033[2J\033[H")
            sys.stdout.flush()

    def pause(self, seconds: float = 0.0) -> None:
        if seconds and self.interactive:
            time.sleep(seconds)

    def wait_for_enter(self) -> None:
        if not self.interactive:
            return
        try:
            input("\nPress ENTER to continue")
        except (EOFError, KeyboardInterrupt):
            pass

    def info(self, message: str) -> None:
        print(message)

    def success(self, message: str) -> None:
        print(message)

    def warning(self, message: str) -> None:
        print(f"WARNING: {message}")

    def error(self, message: str) -> None:
        print(f"ERROR: {message}")

    def show_menu(self, state: WorkspaceState) -> None:
        print("Config manager")
        if self.base_dir is not None:
            print(f"Data directory: {self.base_dir}")
        print()
        print(
            f"Configs stored in {CONFIG_FOLDER} "
            f"({'Created' if state.configs_exists else 'Not found'})"
        )
        print(
            f"Info stored in {INFO_FILE} (for configs. "
            f"{'Created' if state.info_exists else 'Not found'})"
        )
        print(
            f"And {SYMLINKS_FILE} (for symlinks. "
            f"{'Created' if state.symlinks_exists else 'Not found'})"
        )
        print()
        print("1. Search and Copy configs (Only with info in paths_info.py)")
        print("2. Deploy symlinks")
        print("3. Return configs")
        print("4. Check statistics")
        print("5. Exit")

    def ask_choice(self) -> str:
        return input("Select options (1-5): ")

    def show_found(self, found: list[ProgramConfigs]) -> None:
        print("Found:")
        for group in found:
            print(f"{len(group.paths)} config-files for {group.name}:")
            for path in group.paths:
                print(path)
            print()

    def show_statistics(self, stats: Statistics) -> None:
        print("Statistics:")
        if stats.state.configs_exists:
            print(f"You have {stats.config_files} configs in {CONFIG_FOLDER}")
        if stats.state.info_exists:
            print(f"{stats.info_records} records in {INFO_FILE}")
        if stats.state.symlinks_exists:
            print(f"{stats.symlink_records} records in {SYMLINKS_FILE}")
        if not stats.state.any_exists:
            print("No statistics available")

    def show_result(self, title: str, result: OperationResult) -> None:
        print(
            f"{title}: {result.succeeded} done, "
            f"{result.skipped} skipped, {result.failed} failed"
        )


if RICH_AVAILABLE:

    class RichUI(PromptMixin):
        def __init__(self, console: "Console | None" = None, interactive: bool | None = None) -> None:
            if interactive is None:
                interactive = bool(sys.stdin.isatty() and sys.stdout.isatty())
            self.interactive = interactive
            self.console = console or Console(highlight=False)
            self.base_dir = None

        def clear(self) -> None:
            if self.interactive:
                self.console.clear()

        def pause(self, seconds: float = 0.0) -> None:
            if seconds and self.interactive:
                time.sleep(seconds)

        def wait_for_enter(self) -> None:
            if not self.interactive:
                return
            try:
                self.console.input("\n[dim]Press ENTER to continue[/]")
            except (EOFError, KeyboardInterrupt):
                pass

        def _message(self, icon: str, message: str, style: str) -> None:
            self.console.print(Text(f"{icon} {message}", style=style))

        def info(self, message: str) -> None:
            self._message("•", message, "cyan")

        def success(self, message: str) -> None:
            self._message("✓", message, "green")

        def warning(self, message: str) -> None:
            self._message("!", message, "yellow")

        def error(self, message: str) -> None:
            self._message("✗", message, "bold red")

        def _status(self, exists: bool) -> "Text":
            if exists:
                return Text("created", style="green")
            return Text("not found", style="yellow")

        def show_menu(self, state: WorkspaceState) -> None:
            header = Text("Config Manager", style="bold bright_cyan")
            header.append("\nBack up dotfiles, deploy symlinks, restore safely", style="dim")
            if self.base_dir is not None:
                header.append(f"\nData directory: {self.base_dir}", style="dim")
            self.console.print(
                Panel(
                    header,
                    border_style="bright_cyan",
                    box=ROUNDED,
                    padding=(0, 2),
                )
            )

            status = Table(box=SIMPLE, show_header=False, padding=(0, 2))
            status.add_column("Item", style="bold")
            status.add_column("State")
            status.add_row(f"{CONFIG_FOLDER}/", self._status(state.configs_exists))
            status.add_row(INFO_FILE, self._status(state.info_exists))
            status.add_row(SYMLINKS_FILE, self._status(state.symlinks_exists))
            self.console.print(
                Panel(status, title="Storage", title_align="left", border_style="bright_black")
            )

            menu = Table(box=None, show_header=False, padding=(0, 2))
            menu.add_column("Key", style="bold bright_cyan", width=3)
            menu.add_column("Action")
            menu.add_row("1", "Search and copy configs")
            menu.add_row("2", "Deploy symlinks")
            menu.add_row("3", "Return configs")
            menu.add_row("4", "Check statistics")
            menu.add_row("5", "Exit")
            self.console.print(
                Panel(menu, title="Menu", title_align="left", border_style="bright_black")
            )

        def ask_choice(self) -> str:
            self.console.print()
            return self.console.input("[bold bright_cyan]Select option (1-5): [/]")

        def show_found(self, found: list[ProgramConfigs]) -> None:
            if not any(group.paths for group in found):
                self.console.print(
                    Panel(
                        "No configuration files found. Add programs in paths_info.py.",
                        title="Found",
                        border_style="yellow",
                    )
                )
                return
            table = Table(
                title="Found configuration files",
                box=ROUNDED,
                header_style="bold bright_cyan",
                title_style="bold",
            )
            table.add_column("Program", style="bold")
            table.add_column("Count", justify="right")
            table.add_column("Paths")
            for group in found:
                if group.paths:
                    paths = "\n".join(str(path) for path in group.paths)
                    table.add_row(group.name, str(len(group.paths)), paths)
                else:
                    table.add_row(
                        Text(group.name, style="dim"),
                        Text("0", style="dim"),
                        Text("—", style="dim"),
                    )
            self.console.print(table)

        def show_statistics(self, stats: Statistics) -> None:
            if not stats.state.any_exists:
                self.console.print(
                    Panel("No statistics available", title="Statistics", border_style="yellow")
                )
                return
            table = Table(
                title="Statistics",
                box=ROUNDED,
                header_style="bold bright_cyan",
                title_style="bold",
            )
            table.add_column("Storage")
            table.add_column("Records", justify="right", style="bold")
            if stats.state.configs_exists:
                table.add_row(f"{CONFIG_FOLDER}/", str(stats.config_files))
            if stats.state.info_exists:
                table.add_row(INFO_FILE, str(stats.info_records))
            if stats.state.symlinks_exists:
                table.add_row(SYMLINKS_FILE, str(stats.symlink_records))
            self.console.print(table)

        def show_result(self, title: str, result: OperationResult) -> None:
            if result.failed:
                border = "red"
            elif result.skipped:
                border = "yellow"
            else:
                border = "green"
            summary = Text()
            summary.append(f"done {result.succeeded}", style="bold green")
            summary.append("  ·  ")
            summary.append(f"skipped {result.skipped}", style="yellow")
            summary.append("  ·  ")
            summary.append(f"failed {result.failed}", style="bold red")
            self.console.print(
                Panel(summary, title=title, title_align="left", border_style=border, box=ROUNDED)
            )


def create_ui(plain: bool = False):
    if (
        not plain
        and RICH_AVAILABLE
        and sys.stdin.isatty()
        and sys.stdout.isatty()
        and "NO_COLOR" not in os.environ
    ):
        return RichUI()
    return PlainUI()
