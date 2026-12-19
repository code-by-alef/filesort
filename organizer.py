import argparse
import os
import stat
import sys
from dataclasses import dataclass
from pathlib import Path


EXTENSION_CATEGORIES = {
    ".pdf": "Documents",
    ".txt": "Documents",
    ".doc": "Documents",
    ".docx": "Documents",
    ".jpg": "Images",
    ".jpeg": "Images",
    ".png": "Images",
    ".gif": "Images",
    ".webp": "Images",
    ".zip": "Archives",
    ".rar": "Archives",
    ".7z": "Archives",
    ".gz": "Archives",
}
VERSION = "1.0.0"
CONFLICT_POLICIES = ("cancel", "skip", "rename")


@dataclass(frozen=True)
class Entry:
    source: Path
    destination: Path
    identity: tuple[int, int]
    suggested: Path | None = None
    blocked: str | None = None


@dataclass(frozen=True)
class Plan:
    folder: Path
    identity: tuple[int, int]
    entries: tuple[Entry, ...]


@dataclass(frozen=True)
class Result:
    moved: int = 0
    skipped: int = 0
    errors: tuple[str, ...] = ()
    cancelled: bool = False


def inspect(path: Path) -> os.stat_result | None:
    try:
        return path.lstat()
    except FileNotFoundError:
        return None


def is_link(info: os.stat_result) -> bool:
    attributes = getattr(info, "st_file_attributes", 0)
    return stat.S_ISLNK(info.st_mode) or bool(attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def entry_identity(path: Path, info: os.stat_result) -> tuple[int, int]:
    if os.name == "nt":
        from windows_files import read_identity

        return read_identity(path, directory=stat.S_ISDIR(info.st_mode))
    return info.st_dev, info.st_ino


def suggest_name(destination: Path, reserved: set[Path]) -> Path:
    number = 1
    while True:
        candidate = destination.with_name(
            f"{destination.stem}_{number}{destination.suffix}"
        )
        if candidate not in reserved and inspect(candidate) is None:
            return candidate
        number += 1


def make_plan(folder: Path) -> Plan:
    folder = Path(os.path.abspath(folder))
    root = inspect(folder)
    if root is None or is_link(root) or not stat.S_ISDIR(root.st_mode):
        raise NotADirectoryError(f"expected an existing folder that is not a link: {folder}")
    root_identity = entry_identity(folder, root)

    planned = []
    for source in sorted(folder.iterdir(), key=lambda path: (path.name.casefold(), path.name)):
        info = inspect(source)
        if info is None or not (stat.S_ISREG(info.st_mode) or is_link(info)):
            continue
        category = EXTENSION_CATEGORIES.get(source.suffix.lower(), "Other")
        destination = folder / category / source.name
        identity = (0, 0)
        blocked = None
        if is_link(info):
            blocked = "source is a link or reparse point"
        else:
            try:
                identity = entry_identity(source, info)
            except OSError as error:
                blocked = f"source unavailable ({error})"
        planned.append(Entry(source, destination, identity, blocked=blocked))

    reserved = {entry.destination for entry in planned if not entry.blocked}
    entries = []
    for entry in planned:
        if entry.blocked:
            entries.append(entry)
            continue
        destination = entry.destination
        parent = inspect(destination.parent)
        if parent is not None and (is_link(parent) or not stat.S_ISDIR(parent.st_mode)):
            blocked = f"{destination.parent.name} is not a directory."
            if is_link(parent):
                blocked = f"{destination.parent.name} is a link or reparse point."
            entry = Entry(entry.source, destination, entry.identity, blocked=blocked)
        elif parent is not None and inspect(destination) is not None:
            suggested = suggest_name(destination, reserved)
            reserved.add(suggested)
            entry = Entry(entry.source, destination, entry.identity, suggested=suggested)
        entries.append(entry)
    return Plan(folder, root_identity, tuple(entries))


def execute(plan: Plan, conflicts: str, *, confirmed: bool) -> Result:
    if conflicts not in CONFLICT_POLICIES:
        raise ValueError("unknown conflict policy")
    if not confirmed or (conflicts == "cancel" and any(e.suggested for e in plan.entries)):
        return Result(cancelled=True)
    if not plan.entries:
        return Result()
    if os.name != "nt":
        return Result(errors=("Folder organization is supported on Windows.",))

    from windows_files import lock_folder, move_file

    moved = 0
    skipped = 0
    errors = []
    try:
        with lock_folder(plan.folder, plan.identity):
            for entry in plan.entries:
                if entry.blocked or (entry.suggested and conflicts == "skip"):
                    skipped += 1
                    continue
                destination = entry.suggested or entry.destination
                try:
                    move_file(entry.source, destination, entry.identity)
                except OSError as error:
                    errors.append(f"{entry.source.name}: {error}")
                else:
                    moved += 1
    except OSError as error:
        errors.append(f"{plan.folder.name}: {error}")
    return Result(moved, skipped, tuple(errors))

def print_preview(plan: Plan) -> None:
    if not plan.entries:
        print("No files to classify.")
        return
    for entry in plan.entries:
        relative = entry.destination.relative_to(plan.folder).as_posix()
        print(f"{entry.source.name} -> {relative}")
        if entry.blocked:
            print(f"  Blocked: {entry.blocked}")
        elif entry.suggested:
            suggested = entry.suggested.relative_to(plan.folder).as_posix()
            print(f"  Conflict: {relative} already exists.")
            print(f"  Recommended: use another name ({suggested}).")
            print("  Option: stop the operation.")
            print("  Option: skip the conflicting file.")


def main() -> int:
    parser = argparse.ArgumentParser(prog="FolderFlow", description="Preview and organize files.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    parser.add_argument("folder", type=Path, help="Folder containing the files to preview")
    parser.add_argument("--apply", action="store_true", help="Request organization after preview")
    parser.add_argument("--conflicts", choices=CONFLICT_POLICIES, default="cancel",
                        help="Conflict policy when organizing (default: cancel)")
    args = parser.parse_args()

    try:
        plan = make_plan(args.folder)
    except NotADirectoryError as error:
        parser.error(str(error))
    except OSError as error:
        print(f"Unable to preview files: {error}", file=sys.stderr)
        return 1

    print_preview(plan)
    if not args.apply or not plan.entries:
        return 0
    if args.conflicts == "cancel" and any(entry.suggested for entry in plan.entries):
        print("Cancelled: conflicts were found. Choose --conflicts rename or skip to proceed.")
        return 0

    try:
        answer = input(f"Organize files with conflict policy '{args.conflicts}'? [y/N] ")
    except (EOFError, KeyboardInterrupt):
        answer = ""
        print()
    result = execute(plan, args.conflicts, confirmed=answer.strip().lower() in {"y", "yes"})
    if result.cancelled:
        print("Cancelled. No files moved.")
        return 0
    print(f"Moved: {result.moved} | Skipped: {result.skipped} | Errors: {len(result.errors)}")
    for error in result.errors:
        print(error, file=sys.stderr)
    return int(bool(result.errors))


if __name__ == "__main__":
    sys.exit(main())
