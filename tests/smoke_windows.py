"""Check the packaged CLI from a temporary working directory on Windows."""

import hashlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def run(executable, arguments, cwd, answer=None):
    result = subprocess.run(
        [executable, *arguments], cwd=cwd, input=answer, capture_output=True,
        text=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1", "PATH": ""},
        timeout=60,
    )
    if result.returncode != 0:
        raise AssertionError(f"Exit code {result.returncode}\n{result.stdout}\n{result.stderr}")
    return result.stdout


def main():
    executable = Path(sys.argv[1]).resolve()
    with executable.open("rb") as artifact:
        digest = hashlib.sha256(artifact.read()).hexdigest()
    assert executable.with_suffix(".exe.sha256").read_text().split()[0] == digest

    with tempfile.TemporaryDirectory(prefix="FolderFlow test ") as temp:
        root = Path(temp)
        folder = root / "pasta de revisão"
        images = folder / "Images"
        images.mkdir(parents=True)
        source = folder / "revisão final.JPG"
        source.write_bytes(b"new content")
        occupied = images / source.name
        occupied.write_bytes(b"existing content")
        suggested = images / "revisão final_1.JPG"

        assert run(executable, ["--version"], root).strip() == "FolderFlow 1.0.0"
        preview = run(executable, [folder], root)
        assert "Images/revisão final_1.JPG" in preview
        assert source.is_file() and not suggested.exists()
        cancel = run(executable, [folder, "--apply", "--conflicts", "rename"], root, "n\n")
        assert "Cancelled. No files moved." in cancel and source.is_file()
        applied = run(executable, [folder, "--apply", "--conflicts", "rename"], root, "y\n")
        assert "Moved: 1 | Skipped: 0 | Errors: 0" in applied
        assert not source.exists()
        assert occupied.read_bytes() == b"existing content"
        assert suggested.read_bytes() == b"new content"
        print(preview, end="")
        print(applied, end="")
        print(f"Windows executable smoke test passed. SHA-256 {digest}")


if __name__ == "__main__":
    main()
