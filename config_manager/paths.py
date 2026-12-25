from dataclasses import dataclass
from pathlib import Path

INFO_MODULE = "paths_info.py"
CONFIG_FOLDER = "Configs"
INFO_FILE = "info.csv"
SYMLINKS_FILE = "symlink.csv"


@dataclass(frozen=True)
class DataPaths:
    base_dir: Path

    def __post_init__(self) -> None:
        object.__setattr__(self, "base_dir", Path(self.base_dir).expanduser().resolve())

    @classmethod
    def from_base(cls, base_dir: str | Path | None = None) -> "DataPaths":
        return cls(Path.cwd() if base_dir is None else Path(base_dir))

    @property
    def config_dir(self) -> Path:
        return self.base_dir / CONFIG_FOLDER

    @property
    def info_file(self) -> Path:
        return self.base_dir / INFO_FILE

    @property
    def symlinks_file(self) -> Path:
        return self.base_dir / SYMLINKS_FILE

    def resolve(self, value: str | Path) -> Path:
        path = Path(value)
        if path.is_absolute():
            return path
        return self.base_dir / path

    def store_path(self, path: str | Path) -> str:
        path = Path(path)
        try:
            return path.relative_to(self.base_dir).as_posix()
        except ValueError:
            return str(path)

    def program_dir(self, program: str) -> Path:
        return self.config_dir / program
