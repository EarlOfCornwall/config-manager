import argparse

from .paths import DataPaths
from .services import ConfigService
from .ui import create_ui


def run(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Manage and back up config files.")
    parser.add_argument(
        "--data-dir",
        default=None,
        help="Directory for Configs/, info.csv and symlink.csv (default: current directory).",
    )
    parser.add_argument(
        "--plain",
        action="store_true",
        help="Disable the rich terminal interface.",
    )
    args = parser.parse_args(argv)

    ui = create_ui(plain=args.plain)
    paths = DataPaths.from_base(args.data_dir)
    ui.base_dir = paths.base_dir
    service = ConfigService(paths, reporter=ui)

    try:
        ui.clear()
        service.ensure_workspace(ui.confirm)

        while True:
            state = service.workspace_state()
            ui.clear()
            ui.show_menu(state)
            choice = ui.ask_choice().strip()

            if choice == "1":
                found = service.search()
                ui.show_found(found)
                if any(group.paths for group in found) and ui.confirm(
                    "Copy found configs?", True
                ):
                    try:
                        result = service.copy_configs(found)
                        ui.show_result("Copy", result)
                    except Exception as exc:  # noqa: BLE001
                        ui.error(f"Something went wrong: {exc}")
                ui.wait_for_enter()
            elif choice == "2":
                try:
                    result = service.deploy_symlinks(ui.confirm)
                    ui.show_result("Deploy symlinks", result)
                except Exception as exc:  # noqa: BLE001
                    ui.error(f"Something went wrong: {exc}")
                ui.wait_for_enter()
            elif choice == "3":
                try:
                    result = service.restore_configs(ui.confirm)
                    ui.show_result("Restore", result)
                except Exception as exc:  # noqa: BLE001
                    ui.error(f"Something went wrong: {exc}")
                ui.wait_for_enter()
            elif choice == "4":
                ui.show_statistics(service.statistics())
                ui.wait_for_enter()
            elif choice == "5":
                ui.info("Goodbye.")
                return 0
            else:
                ui.warning("Invalid option. Please enter 1-5.")
    except (EOFError, KeyboardInterrupt):
        print()
        ui.info("Goodbye.")
        return 0


def main() -> None:
    raise SystemExit(run())
