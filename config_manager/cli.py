import argparse

from .paths import DataPaths
from .services import ConfigService
from .ui import PlainUI


def run(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Manage and back up config files.")
    parser.add_argument(
        "--data-dir",
        default=None,
        help="Directory for Configs/, info.csv and symlink.csv (default: current directory).",
    )
    args = parser.parse_args(argv)

    ui = PlainUI()
    paths = DataPaths.from_base(args.data_dir)
    service = ConfigService(paths, reporter=ui)

    ui.clear()
    service.ensure_workspace(ui.confirm)

    while True:
        state = service.workspace_state()
        ui.clear()
        ui.show_menu(state)
        choice = ui.ask_choice()

        if choice == "1":
            found = service.search()
            ui.show_found(found)
            if ui.confirm("Copy found configs?", True):
                try:
                    service.copy_configs(found)
                except Exception as exc:  # noqa: BLE001
                    ui.error(f"Something went wrong: {exc}")
            ui.wait_for_enter()
        elif choice == "2":
            try:
                service.deploy_symlinks(ui.confirm)
            except Exception as exc:  # noqa: BLE001
                ui.error(f"Something went wrong: {exc}")
            ui.wait_for_enter()
        elif choice == "3":
            try:
                service.restore_configs(ui.confirm)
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
            ui.warning("Invalid option. Please enter 1-5")


def main() -> None:
    raise SystemExit(run())
