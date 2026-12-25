import os
from typing import Callable

PRIVATE_DIR_MODE = 0o700
PRIVATE_FILE_MODE = 0o600


def _warn(warn: Callable[[str], None] | None, message: str) -> None:
    if warn is not None:
        warn(message)


def secure_directory(
    path: str | os.PathLike,
    *,
    create: bool = False,
    warn: Callable[[str], None] | None = None,
) -> None:
    path = os.fspath(path)
    if create and not os.path.lexists(path):
        os.makedirs(path, mode=PRIVATE_DIR_MODE, exist_ok=True)
    if not os.path.lexists(path):
        return
    if os.path.islink(path):
        _warn(warn, f"Skipping permissions for symlink directory: {path}")
        return
    if not os.path.isdir(path):
        return
    try:
        os.chmod(path, PRIVATE_DIR_MODE)
    except OSError as exc:
        _warn(warn, f"Could not restrict permissions for {path}: {exc}")


def secure_file(
    path: str | os.PathLike,
    *,
    create: bool = False,
    warn: Callable[[str], None] | None = None,
) -> None:
    path = os.fspath(path)
    if create and not os.path.lexists(path):
        try:
            fd = os.open(
                path,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                PRIVATE_FILE_MODE,
            )
            os.close(fd)
        except FileExistsError:
            pass
    if not os.path.lexists(path):
        return
    if os.path.islink(path):
        _warn(warn, f"Skipping permissions for symlink file: {path}")
        return
    if not os.path.isfile(path):
        return
    try:
        os.chmod(path, PRIVATE_FILE_MODE)
    except OSError as exc:
        _warn(warn, f"Could not restrict permissions for {path}: {exc}")


def open_private_append(path: str | os.PathLike):
    path = os.fspath(path)
    if os.path.islink(path):
        raise OSError(f"Refusing to append to symlink: {path}")
    flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT
    flags |= getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags, PRIVATE_FILE_MODE)
    try:
        if hasattr(os, "fchmod"):
            os.fchmod(fd, PRIVATE_FILE_MODE)
        else:  # pragma: no cover - Windows fallback
            os.chmod(path, PRIVATE_FILE_MODE)
    except Exception:
        os.close(fd)
        raise
    return os.fdopen(fd, "a", encoding="UTF-8", newline="")
