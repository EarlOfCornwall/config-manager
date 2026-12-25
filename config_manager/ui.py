import os
import time

from .models import ProgramConfigs, Statistics, WorkspaceState
from .paths import CONFIG_FOLDER, INFO_FILE, SYMLINKS_FILE


class PlainUI:
    def clear(self) -> None:
        if os.name == "posix":
            os.system("clear")

    def confirm(self, question: str, default: bool = False) -> bool:
        suffix = "(Y/n)" if default else "(N/y)"
        answer = input(f"{question} {suffix} ")
        return answer in "Yy"

    def pause(self, seconds: float = 0.0) -> None:
        if seconds:
            time.sleep(seconds)

    def wait_for_enter(self) -> None:
        input("\nPress ENTER to continue")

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
        print(f"1. Search and Copy configs (Only with info in paths_info.py)")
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
