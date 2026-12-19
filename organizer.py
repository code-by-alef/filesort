import argparse
import sys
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


def is_occupied(path: Path) -> bool:
    return path.exists() or path.is_symlink()


def suggest_name(destination: Path, reserved: set[Path]) -> Path:
    number = 1
    while True:
        candidate = destination.with_name(
            f"{destination.stem}_{number}{destination.suffix}"
        )
        if candidate not in reserved and not is_occupied(candidate):
            return candidate
        number += 1


def preview(folder: Path) -> None:
    files = sorted(
        (path for path in folder.iterdir() if path.is_file()),
        key=lambda path: (path.name.casefold(), path.name),
    )
    planned = {}
    for source in files:
        category = EXTENSION_CATEGORIES.get(source.suffix.lower(), "Other")
        planned[source] = folder / category / source.name

    if not planned:
        print("No files to classify.")
        return

    reserved = set(planned.values())
    for source, destination in planned.items():
        relative = destination.relative_to(folder).as_posix()
        print(f"{source.name} -> {relative}")
        if is_occupied(destination.parent) and not destination.parent.is_dir():
            print(f"  Blocked: {destination.parent.name} is not a directory.")
        elif is_occupied(destination):
            suggested = suggest_name(destination, reserved)
            reserved.add(suggested)
            print(f"  Conflict: {relative} already exists.")
            print(f"  Recommended: use another name ({suggested.relative_to(folder).as_posix()}).")
            print("  Option: stop the operation.")
            if destination.is_file():
                print("  Option: replace the existing file.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Preview how files would be organized.")
    parser.add_argument("folder", type=Path, help="Folder containing the files to preview")
    args = parser.parse_args()

    try:
        if not args.folder.is_dir():
            parser.error(f"expected an existing folder: {args.folder}")
        preview(args.folder)
    except OSError as error:
        print(f"Unable to preview files: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
