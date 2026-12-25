import hashlib
import os
import shutil
import uuid
from typing import Callable

from paths_info import POPULAR_CONFIGS

from .models import (
    ConfigRecord,
    OperationResult,
    ProgramConfigs,
    Statistics,
    SymlinkRecord,
    WorkspaceState,
)
from .paths import DataPaths
from .permissions import secure_directory, secure_file
from .reporter import NullReporter, Reporter
from .storage import ConfigStorage

Confirmer = Callable[[str, bool], bool]


def _norm_path(value: str | os.PathLike) -> str:
    return os.path.normpath(os.path.abspath(os.path.expanduser(os.fspath(value))))


def search_for_popular_configs(
    popular: dict | None = None,
    reporter: Reporter | None = None,
) -> list[ProgramConfigs]:
    popular = POPULAR_CONFIGS if popular is None else popular
    found: list[ProgramConfigs] = []
    for program, info in popular.items():
        paths: list = []
        seen: set[str] = set()
        for file in info["files"]:
            for base in info["paths"]:
                expanded = os.path.expanduser(base)
                full_path = os.path.normpath(os.path.join(expanded, file))
                key = _norm_path(full_path)
                if key in seen:
                    continue
                seen.add(key)
                if os.path.exists(full_path):
                    paths.append(full_path)
                elif os.path.lexists(full_path) and reporter is not None:
                    reporter.warning(f"Skipping broken symlink: {full_path}")
        found.append(ProgramConfigs(program, paths))
    return found


class ConfigService:
    def __init__(
        self,
        paths: DataPaths,
        reporter: Reporter | None = None,
        popular: dict | None = None,
    ) -> None:
        self.paths = paths
        self.storage = ConfigStorage(paths)
        self.reporter = reporter or NullReporter()
        self.popular = POPULAR_CONFIGS if popular is None else popular

    def workspace_state(self) -> WorkspaceState:
        return WorkspaceState(
            configs_exists=self.paths.config_dir.exists(),
            info_exists=self.paths.info_file.exists(),
            symlinks_exists=self.paths.symlinks_file.exists(),
        )

    def _harden_storage_permissions(self) -> None:
        secure_directory(self.paths.config_dir, warn=self.reporter.warning)
        if (
            self.paths.config_dir.exists()
            and not os.path.islink(self.paths.config_dir)
        ):
            try:
                children = list(self.paths.config_dir.iterdir())
            except OSError as exc:
                self.reporter.warning(
                    f"Could not inspect {self.paths.config_dir}: {exc}"
                )
            else:
                for child in children:
                    if child.is_dir() and not child.is_symlink():
                        secure_directory(child, warn=self.reporter.warning)
        secure_file(self.paths.info_file, warn=self.reporter.warning)
        secure_file(self.paths.symlinks_file, warn=self.reporter.warning)

    def ensure_workspace(self, confirm: Confirmer) -> WorkspaceState:
        if not self.paths.config_dir.exists():
            if confirm(
                f"Would you like to create ./{self.paths.config_dir.name}/ folder for config storage?",
                True,
            ):
                secure_directory(
                    self.paths.config_dir,
                    create=True,
                    warn=self.reporter.warning,
                )
                self.reporter.success(f"Successfully created {self.paths.config_dir}")
        if not self.paths.info_file.exists():
            if confirm(
                f"Would you like to create ./{self.paths.info_file.name} file for info storage?",
                True,
            ):
                secure_file(
                    self.paths.info_file,
                    create=True,
                    warn=self.reporter.warning,
                )
                self.reporter.success(f"Successfully created {self.paths.info_file}")
        if not self.paths.symlinks_file.exists():
            if confirm(
                f"Would you like to create ./{self.paths.symlinks_file.name} file for symlink info storage?",
                True,
            ):
                secure_file(
                    self.paths.symlinks_file,
                    create=True,
                    warn=self.reporter.warning,
                )
                self.reporter.success(f"Successfully created {self.paths.symlinks_file}")
        self._harden_storage_permissions()
        return self.workspace_state()

    def search(self) -> list[ProgramConfigs]:
        return search_for_popular_configs(self.popular, self.reporter)

    @staticmethod
    def _same_source(first: str, second: str) -> bool:
        return _norm_path(first) == _norm_path(second)

    @staticmethod
    def _symlink_target(source_path: str) -> str:
        target = os.readlink(source_path)
        if not os.path.isabs(target):
            target = os.path.join(os.path.dirname(os.path.abspath(source_path)), target)
        return target

    def _destination_available(
        self,
        destination,
        program: str,
        source,
        records: list[ConfigRecord],
    ) -> bool:
        target_key = _norm_path(destination)
        matching = [
            record
            for record in records
            if _norm_path(self.paths.resolve(record.copy_path)) == target_key
        ]
        if matching:
            return all(
                record.program == program
                and self._same_source(record.source_path, str(source))
                for record in matching
            )
        return not os.path.lexists(destination)

    def _choose_destination(
        self,
        program: str,
        source,
        records: list[ConfigRecord],
    ):
        source = os.fspath(source)
        program_dir = self.paths.program_dir(program)
        base = program_dir / os.path.basename(source)
        if self._destination_available(base, program, source, records):
            return base

        digest = hashlib.sha1(_norm_path(source).encode("utf-8")).hexdigest()[:8]
        source_path = os.path.normpath(source)
        if os.path.isdir(source_path):
            name = f"{os.path.basename(source_path)}__{digest}"
        else:
            stem, suffix = os.path.splitext(os.path.basename(source_path))
            name = f"{stem}__{digest}{suffix}"
        candidate = program_dir / name
        counter = 2
        while not self._destination_available(candidate, program, source, records):
            if os.path.isdir(source_path):
                candidate = program_dir / f"{name}_{counter}"
            else:
                positioned = f"{stem}__{digest}_{counter}{suffix}"
                candidate = program_dir / positioned
            counter += 1
        return candidate

    @staticmethod
    def _remove_path(path) -> None:
        path = os.fspath(path)
        if os.path.isdir(path) and not os.path.islink(path):
            shutil.rmtree(path)
        elif os.path.lexists(path):
            os.unlink(path)

    def _copy_atomic(self, source: str, destination) -> None:
        destination = os.fspath(destination)
        parent = os.path.dirname(destination)
        secure_directory(parent, create=True, warn=self.reporter.warning)
        temp_path = os.path.join(
            parent, f".{os.path.basename(destination)}.tmp-{uuid.uuid4().hex}"
        )
        try:
            if os.path.isdir(source):
                os.mkdir(temp_path, 0o700)
                shutil.copytree(source, temp_path, symlinks=False, dirs_exist_ok=True)
            else:
                fd = os.open(
                    temp_path,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                    0o600,
                )
                os.close(fd)
                shutil.copy2(source, temp_path, follow_symlinks=True)
            if os.path.lexists(destination):
                self._remove_path(destination)
            os.replace(temp_path, destination)
        except Exception:
            if os.path.lexists(temp_path):
                self._remove_path(temp_path)
            raise

    def copy_configs(self, found: list[ProgramConfigs]) -> OperationResult:
        result = OperationResult()
        if not self.paths.config_dir.exists():
            raise FileNotFoundError(
                f"Dir ./{self.paths.config_dir.name}/ not found. Program can create it. Reopen program."
            )

        records = self.storage.read_config_records(warn=self.reporter.warning)
        for group in found:
            for source_path in group.paths:
                source = os.fspath(source_path)
                try:
                    destination = self._choose_destination(group.name, source, records)
                    self._copy_atomic(source, destination)
                    stored_copy = self.paths.store_path(destination)
                    self.reporter.success(f"Copied '{source}' into '{stored_copy}'")
                    if os.path.islink(source):
                        self.reporter.info(
                            f"That was a symlink. Original file is on {os.readlink(source)}"
                        )
                    record = ConfigRecord(group.name, source, stored_copy)
                    if self.paths.info_file.exists():
                        try:
                            self.storage.upsert_config_record(
                                record, warn=self.reporter.warning
                            )
                        except Exception as exc:  # noqa: BLE001
                            self.reporter.error(
                                f"Copied '{source}', but failed to write {self.paths.info_file.name}: {exc}"
                            )
                            result.failed += 1
                            records.append(record)
                            continue
                    else:
                        self.reporter.warning(
                            f"{self.paths.info_file.name} does not exist. "
                            "Program can't log info about copied configs."
                        )
                    records.append(record)
                    result.succeeded += 1
                except Exception as exc:  # noqa: BLE001 - report and continue
                    self.reporter.error(f"Something went wrong: {exc}")
                    result.failed += 1
        self.reporter.info("Done copying configs.")
        return result

    def _unique_backup_path(self, source_path: str) -> str:
        candidate = source_path + ".backup"
        counter = 1
        while os.path.lexists(candidate):
            candidate = f"{source_path}.backup.{counter}"
            counter += 1
        return candidate

    def _create_backup(self, source_path: str, backup_path: str) -> None:
        try:
            if os.path.isdir(source_path):
                os.mkdir(backup_path, 0o700)
                shutil.copytree(
                    source_path,
                    backup_path,
                    symlinks=True,
                    dirs_exist_ok=True,
                )
            else:
                fd = os.open(
                    backup_path,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                    0o600,
                )
                os.close(fd)
                shutil.copy2(source_path, backup_path, follow_symlinks=True)
        except Exception:
            if os.path.lexists(backup_path):
                self._remove_path(backup_path)
            raise

    def _restore_backup(self, backup_path: str, source_path: str) -> None:
        if os.path.lexists(source_path):
            self._remove_path(source_path)
        shutil.move(backup_path, source_path)

    def deploy_symlinks(self, confirm: Confirmer) -> OperationResult:
        result = OperationResult()
        if not self.paths.config_dir.exists() or not self.paths.info_file.exists():
            raise FileNotFoundError(
                f"There is no {self.paths.config_dir.name} or {self.paths.info_file.name}. "
                "Can't turn configs into symlinks"
            )

        records = self.storage.read_config_records(warn=self.reporter.warning)
        missing_copies = [
            record
            for record in records
            if not self.paths.resolve(record.copy_path).exists()
        ]
        if missing_copies:
            self.reporter.warning(
                f"{len(missing_copies)} record(s) in {self.paths.info_file.name} "
                "point to missing saved configs."
            )
            if not confirm("Continue anyway?", False):
                result.skipped += len(records)
                return result

        for record in records:
            source_path = record.source_path
            copy_path = self.paths.resolve(record.copy_path)
            if not copy_path.exists():
                self.reporter.error(
                    f"Saved config is missing for {source_path}: {record.copy_path}"
                )
                result.failed += 1
                continue
            parent = os.path.dirname(os.path.abspath(os.path.expanduser(source_path)))
            if not os.path.isdir(parent):
                self.reporter.error(
                    f"Parent directory does not exist for {source_path}: {parent}"
                )
                result.failed += 1
                continue
            if os.path.islink(source_path) and self._same_source(
                self._symlink_target(source_path), str(copy_path)
            ):
                self.reporter.info(f"{source_path} is already a symlink to {record.copy_path}")
                result.skipped += 1
                continue
            if not confirm(
                f"Do you agree with turning {source_path} to symlink with path on {record.copy_path}?",
                False,
            ):
                result.skipped += 1
                continue
            if not confirm(
                f"{source_path} will be deleted. "
                f"If {record.copy_path} is corrupted you can lose your config. Continue?",
                False,
            ):
                result.skipped += 1
                continue

            backup_path = "No backup"
            backup_created = False
            source_removed = False
            link_created = False
            try:
                if os.path.lexists(source_path):
                    backup_path = self._unique_backup_path(source_path)
                    self._create_backup(source_path, backup_path)
                    backup_created = True
                    self.reporter.info(
                        f"Created backup file for {source_path} on {backup_path}"
                    )
                    self._remove_path(source_path)
                    source_removed = True
                os.symlink(
                    os.path.abspath(copy_path),
                    source_path,
                    target_is_directory=os.path.isdir(copy_path),
                )
                link_created = True
                if not os.path.islink(source_path) or not self._same_source(
                    self._symlink_target(source_path), str(copy_path)
                ):
                    raise OSError("Symlink verification failed")
                self.reporter.success(
                    f"Successfully created {source_path}(symlink) -> {record.copy_path}(config)"
                )
                if self.paths.symlinks_file.exists():
                    try:
                        self.storage.append_symlink_record(
                            SymlinkRecord(
                                record.program,
                                record.copy_path,
                                record.source_path,
                                backup_path,
                            )
                        )
                    except Exception as log_exc:  # noqa: BLE001
                        self.reporter.warning(
                            f"Symlink created, but failed to write "
                            f"{self.paths.symlinks_file.name}: {log_exc}"
                        )
                else:
                    self.reporter.warning(
                        f"{self.paths.symlinks_file.name} does not exist. "
                        "Program can't log symlink info."
                    )
                result.succeeded += 1
            except Exception as exc:  # noqa: BLE001
                self.reporter.error(f"Something went wrong: {exc}")
                result.failed += 1
                if link_created and os.path.islink(source_path):
                    try:
                        os.unlink(source_path)
                    except OSError:
                        pass
                if backup_created:
                    try:
                        self.reporter.info("Restoring from backup")
                        self._restore_backup(backup_path, source_path)
                        self.reporter.success("Restored")
                    except Exception as restore_exc:  # noqa: BLE001
                        self.reporter.error(
                            f"Restore failed. You can do it manually. "
                            f"{backup_path} - path for backup ({restore_exc})"
                        )
                elif source_removed:
                    self.reporter.error(
                        f"Original {source_path} was removed and no backup is available."
                    )
        self.reporter.info("Done.")
        if self.paths.symlinks_file.exists():
            self.reporter.info(
                f"Info about saved symlinks is in {self.paths.symlinks_file.name}"
            )
        return result

    def restore_configs(self, confirm: Confirmer) -> OperationResult:
        result = OperationResult()
        if not self.paths.config_dir.exists() or not self.paths.info_file.exists():
            raise FileNotFoundError(
                f"There is no {self.paths.config_dir.name} or {self.paths.info_file.name}. "
                "Can't return configs."
            )

        records = self.storage.read_config_records(warn=self.reporter.warning)
        remaining: list[ConfigRecord] = []
        for record in records:
            source_path = record.source_path
            copy_path = self.paths.resolve(record.copy_path)
            if not copy_path.exists():
                self.reporter.error(
                    f"Saved config is missing: {record.copy_path} (for {source_path})"
                )
                result.failed += 1
                remaining.append(record)
                continue

            source_exists = os.path.lexists(source_path)
            if source_exists:
                if not confirm(f"{source_path} exists. Overwrite?", False):
                    self.reporter.info(f"Skip {source_path}")
                    result.skipped += 1
                    remaining.append(record)
                    continue

            parent = os.path.dirname(os.path.abspath(source_path))
            try:
                os.makedirs(parent, exist_ok=True)
            except Exception as exc:  # noqa: BLE001
                self.reporter.error(
                    f"Can't create parent directory {parent} for {source_path}: {exc}"
                )
                result.failed += 1
                remaining.append(record)
                continue

            try:
                if source_exists:
                    self._remove_path(source_path)
            except Exception as exc:  # noqa: BLE001
                self.reporter.error(f"Something went wrong: {exc}")
                self.reporter.info(f"Skip {source_path}.")
                result.failed += 1
                remaining.append(record)
                continue

            self.reporter.info(f"For {record.program}:")
            self.reporter.info(f"Move '{record.copy_path}' to '{source_path}'")
            try:
                shutil.move(str(copy_path), source_path)
                self.reporter.success(f"Restored {source_path}")
                result.succeeded += 1
            except Exception as exc:  # noqa: BLE001
                self.reporter.error(
                    f"Something went wrong for file {record.copy_path} moving to path {source_path}: {exc}"
                )
                result.failed += 1
                remaining.append(record)

        write_failed = False
        if result.succeeded:
            try:
                self.storage.write_config_records(remaining)
                self.reporter.info(
                    f"Removed {result.succeeded} restored record(s) from "
                    f"{self.paths.info_file.name}."
                )
            except Exception as exc:  # noqa: BLE001
                write_failed = True
                self.reporter.error(
                    f"Failed to update {self.paths.info_file.name}: {exc}"
                )

        if remaining and not write_failed:
            if confirm(
                f"Some records were not restored. Do you want to clear "
                f"{self.paths.info_file.name} anyway?",
                False,
            ):
                try:
                    self.storage.write_config_records([])
                    self.reporter.success("Cleared.")
                except Exception as exc:  # noqa: BLE001
                    self.reporter.error(
                        f"Failed to clear {self.paths.info_file.name}: {exc}"
                    )
        return result

    def statistics(self) -> Statistics:
        state = self.workspace_state()
        info_records = (
            len(self.storage.read_config_records(warn=self.reporter.warning))
            if state.info_exists
            else 0
        )
        symlink_records = (
            len(self.storage.read_symlink_records(warn=self.reporter.warning))
            if state.symlinks_exists
            else 0
        )
        return Statistics(
            state=state,
            config_files=self.storage.count_config_files() if state.configs_exists else 0,
            info_records=info_records,
            symlink_records=symlink_records,
        )
