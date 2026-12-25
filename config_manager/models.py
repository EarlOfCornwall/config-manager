from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class ConfigRecord:
    program: str
    source_path: str
    copy_path: str

    def to_row(self) -> list[str]:
        return [self.program, self.source_path, self.copy_path]


@dataclass(frozen=True)
class SymlinkRecord:
    program: str
    config_path: str
    symlink_path: str
    backup_path: str

    def to_row(self) -> list[str]:
        return [self.program, self.config_path, self.symlink_path, self.backup_path]


@dataclass
class ProgramConfigs:
    name: str
    paths: list[Path] = field(default_factory=list)


@dataclass
class OperationResult:
    succeeded: int = 0
    skipped: int = 0
    failed: int = 0

    def add(self, other: "OperationResult") -> "OperationResult":
        self.succeeded += other.succeeded
        self.skipped += other.skipped
        self.failed += other.failed
        return self


@dataclass(frozen=True)
class WorkspaceState:
    configs_exists: bool
    info_exists: bool
    symlinks_exists: bool

    @property
    def any_exists(self) -> bool:
        return self.configs_exists or self.info_exists or self.symlinks_exists


@dataclass(frozen=True)
class Statistics:
    state: WorkspaceState
    config_files: int
    info_records: int
    symlink_records: int
