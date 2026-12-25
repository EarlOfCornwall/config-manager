import csv
import os
import tempfile
from pathlib import Path
from typing import Callable

from .models import ConfigRecord, SymlinkRecord
from .paths import DataPaths
from .permissions import PRIVATE_FILE_MODE, open_private_append


class ConfigStorage:
    """Reads and writes the CSV logs while keeping their legacy schema."""

    def __init__(self, paths: DataPaths) -> None:
        self.paths = paths

    def _read_rows(self, file: Path, width: int, warn: Callable[[str], None] | None = None) -> list[list[str]]:
        if not file.exists():
            return []
        rows: list[list[str]] = []
        seen: set[tuple[str, ...]] = set()
        with open(file, "r", encoding="UTF-8", newline="") as stream:
            reader = csv.reader(stream, quoting=csv.QUOTE_ALL)
            for row in reader:
                if not row:
                    continue
                if len(row) != width or not all(field.strip() for field in row):
                    if warn:
                        warn(f"Skipping malformed row in {file.name}: {row!r}")
                    continue
                key = tuple(row)
                if key in seen:
                    continue
                seen.add(key)
                rows.append(row)
        return rows

    def _write_rows(self, file: Path, rows: list[list[str]]) -> None:
        file.parent.mkdir(parents=True, exist_ok=True)
        fd, temp_name = tempfile.mkstemp(
            dir=file.parent, prefix=f".{file.name}.", suffix=".tmp"
        )
        try:
            with os.fdopen(fd, "w", encoding="UTF-8", newline="") as stream:
                writer = csv.writer(stream, quoting=csv.QUOTE_ALL)
                writer.writerows(rows)
            os.chmod(temp_name, PRIVATE_FILE_MODE)
            os.replace(temp_name, file)
        except Exception:
            try:
                os.unlink(temp_name)
            except OSError:
                pass
            raise

    def _append_row(self, file: Path, row: list[str]) -> None:
        with open_private_append(file) as stream:
            writer = csv.writer(stream, quoting=csv.QUOTE_ALL)
            writer.writerow(row)

    def read_config_records(self, warn: Callable[[str], None] | None = None) -> list[ConfigRecord]:
        rows = self._read_rows(self.paths.info_file, 3, warn=warn)
        return [ConfigRecord(*row) for row in rows]

    def write_config_records(self, records: list[ConfigRecord]) -> None:
        self._write_rows(self.paths.info_file, [record.to_row() for record in records])

    def append_config_record(self, record: ConfigRecord) -> None:
        self._append_row(self.paths.info_file, record.to_row())

    def upsert_config_record(
        self,
        record: ConfigRecord,
        warn: Callable[[str], None] | None = None,
    ) -> None:
        records = self.read_config_records(warn=warn)
        if record in records:
            return
        updated = False
        for index, existing in enumerate(records):
            if (
                existing.program == record.program
                and existing.source_path == record.source_path
            ):
                records[index] = record
                updated = True
                break
        if not updated:
            records.append(record)
        self.write_config_records(records)

    def read_symlink_records(self, warn: Callable[[str], None] | None = None) -> list[SymlinkRecord]:
        rows = self._read_rows(self.paths.symlinks_file, 4, warn=warn)
        return [SymlinkRecord(*row) for row in rows]

    def append_symlink_record(self, record: SymlinkRecord) -> None:
        self._append_row(self.paths.symlinks_file, record.to_row())

    def count_config_files(self) -> int:
        if not self.paths.config_dir.exists():
            return 0
        total = 0
        for _dirpath, _dirnames, filenames in self.paths.config_dir.walk():
            total += len(filenames)
        return total
