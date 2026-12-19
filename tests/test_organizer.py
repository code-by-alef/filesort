import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from organizer import execute, make_plan


SCRIPT = Path(__file__).resolve().parents[1] / "organizer.py"


class OrganizerCLITests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="organizer tests ")
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)

    def create_file(self, relative_path, content=b"example"):
        path = self.folder / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path

    def run_cli(self, *arguments, answer=None):
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPT), *map(str, arguments)],
            capture_output=True,
            text=True,
            input=answer,
            env={**os.environ, "PYTHONUTF8": "1"},
            encoding="utf-8",
            timeout=10,
        )

    def test_classifies_top_level_files_without_creating_destinations(self):
        expected = {
            "relatorio.pdf": "Documents/relatorio.pdf",
            "foto.JPG": "Images/foto.JPG",
            "backup.zip": "Archives/backup.zip",
            "LEIAME": "Other/LEIAME",
            "dados.xyz": "Other/dados.xyz",
        }
        for name in expected:
            self.create_file(name)
        self.create_file("subfolder/nested.pdf")
        before = sorted(self.folder.rglob("*"))

        result = self.run_cli(self.folder)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertCountEqual(
            result.stdout.splitlines(),
            [f"{name} -> {destination}" for name, destination in expected.items()],
        )
        self.assertEqual(sorted(self.folder.rglob("*")), before)
        self.assertTrue(all((self.folder / name).read_bytes() == b"example" for name in expected))

    def test_lists_conflict_options_and_recommends_first_free_name(self):
        source = self.create_file("foto.JPG", b"new image")
        destination = self.create_file("Images/foto.JPG", b"existing image")

        result = self.run_cli(self.folder)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Conflict: Images/foto.JPG already exists.", result.stdout)
        self.assertIn("Recommended: use another name (Images/foto_1.JPG).", result.stdout)
        self.assertIn("Option: stop the operation.", result.stdout)
        self.assertIn("Option: skip the conflicting file.", result.stdout)
        self.assertEqual(source.read_bytes(), b"new image")
        self.assertEqual(destination.read_bytes(), b"existing image")
        self.assertEqual(list(destination.parent.iterdir()), [destination])

    def test_skips_occupied_suffix_and_previews_remaining_files(self):
        self.create_file("foto.JPG")
        self.create_file("Images/foto.JPG")
        self.create_file("Images/foto_1.JPG")
        self.create_file("relatorio.pdf")

        result = self.run_cli(self.folder)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Recommended: use another name (Images/foto_2.JPG).", result.stdout)
        self.assertIn("relatorio.pdf -> Documents/relatorio.pdf", result.stdout)

    def test_reserves_destination_of_another_file_in_the_preview(self):
        self.create_file("foto.JPG")
        self.create_file("Images/foto.JPG")
        self.create_file("foto_1.JPG")

        result = self.run_cli(self.folder)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Recommended: use another name (Images/foto_2.JPG).", result.stdout)
        self.assertIn("foto_1.JPG -> Images/foto_1.JPG", result.stdout)

    def test_reports_when_the_category_directory_cannot_be_used(self):
        self.create_file("Images")
        self.create_file("foto.JPG")

        result = self.run_cli(self.folder)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Blocked: Images is not a directory.", result.stdout)
        self.assertIn("Images -> Other/Images", result.stdout)

    def test_reports_empty_folder(self):
        result = self.run_cli(self.folder)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "No files to classify.")

    def test_rejects_missing_folder_and_file_as_folder(self):
        source = self.create_file("relatorio.pdf")

        for invalid in (self.folder / "missing", source):
            with self.subTest(path=invalid):
                result = self.run_cli(invalid)

                self.assertEqual(result.returncode, 2)
                self.assertIn("expected an existing folder", result.stderr)
                self.assertEqual(result.stdout, "")

    def test_apply_without_confirmation_leaves_source_intact(self):
        source = self.create_file("foto.JPG")
        for answer in ("", "n\n"):
            with self.subTest(answer=answer):
                result = self.run_cli(self.folder, "--apply", answer=answer)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("Cancelled. No files moved.", result.stdout)
                self.assertEqual(list(self.folder.iterdir()), [source])

    def test_default_conflict_policy_cancels_entire_operation(self):
        source = self.create_file("foto.JPG", b"source")
        destination = self.create_file("Images/foto.JPG", b"existing")
        other = self.create_file("relatorio.pdf")
        result = self.run_cli(self.folder, "--apply", answer="yes\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Cancelled: conflicts were found.", result.stdout)
        self.assertEqual(source.read_bytes(), b"source")
        self.assertEqual(destination.read_bytes(), b"existing")
        self.assertTrue(other.is_file())

    @unittest.skipUnless(os.name == "nt", "Windows file movement")
    def test_confirmed_apply_moves_unicode_file_and_repeat_is_empty(self):
        source = self.create_file("relatório final.PDF", b"report")
        result = self.run_cli(self.folder, "--apply", answer="yes\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Moved: 1 | Skipped: 0 | Errors: 0", result.stdout)
        self.assertFalse(source.exists())
        self.assertEqual((self.folder / "Documents" / source.name).read_bytes(), b"report")
        repeated = self.run_cli(self.folder, "--apply", answer="yes\n")
        self.assertEqual(repeated.returncode, 0, repeated.stderr)
        self.assertIn("No files to classify.", repeated.stdout)

    @unittest.skipUnless(os.name == "nt", "Windows file movement")
    def test_skip_and_rename_preserve_the_existing_file(self):
        source = self.create_file("foto.JPG", b"source")
        destination = self.create_file("Images/foto.JPG", b"existing")
        self.create_file("backup.zip")
        skipped = self.run_cli(self.folder, "--apply", "--conflicts", "skip", answer="y\n")
        self.assertEqual(skipped.returncode, 0, skipped.stderr)
        self.assertIn("Moved: 1 | Skipped: 1 | Errors: 0", skipped.stdout)
        self.assertEqual(source.read_bytes(), b"source")
        renamed = self.run_cli(self.folder, "--apply", "--conflicts", "rename", answer="y\n")
        self.assertEqual(renamed.returncode, 0, renamed.stderr)
        self.assertFalse(source.exists())
        self.assertEqual(destination.read_bytes(), b"existing")
        self.assertEqual(destination.with_name("foto_1.JPG").read_bytes(), b"source")

    @unittest.skipUnless(os.name == "nt", "Windows file movement")
    def test_destination_occupied_after_preview_preserves_both_files(self):
        source = self.create_file("foto.JPG", b"source")
        plan = make_plan(self.folder)
        destination = self.create_file("Images/foto.JPG", b"late arrival")
        result = execute(plan, "rename", confirmed=True)
        self.assertEqual(result.moved, 0)
        self.assertEqual(len(result.errors), 1)
        self.assertEqual(source.read_bytes(), b"source")
        self.assertEqual(destination.read_bytes(), b"late arrival")

    @unittest.skipUnless(os.name == "nt", "Windows file movement")
    def test_late_conflict_in_a_suggested_name_preserves_both_files(self):
        source = self.create_file("foto.JPG", b"source")
        original = self.create_file("Images/foto.JPG", b"existing")
        plan = make_plan(self.folder)
        candidate = self.create_file("Images/foto_1.JPG", b"late arrival")
        result = execute(plan, "rename", confirmed=True)
        self.assertEqual(result.moved, 0)
        self.assertEqual(len(result.errors), 1)
        self.assertEqual(source.read_bytes(), b"source")
        self.assertEqual(original.read_bytes(), b"existing")
        self.assertEqual(candidate.read_bytes(), b"late arrival")

    @unittest.skipUnless(os.name == "nt", "Windows file movement")
    def test_replaced_source_is_not_moved(self):
        source = self.create_file("foto.JPG", b"source")
        plan = make_plan(self.folder)
        moved_aside = source.with_name("unrelated.jpg")
        source.rename(moved_aside)
        source.write_bytes(b"replacement")
        result = execute(plan, "skip", confirmed=True)
        self.assertEqual((result.moved, len(result.errors)), (0, 1))
        self.assertIn("source file changed after preview", result.errors[0])
        self.assertEqual(source.read_bytes(), b"replacement")
        self.assertEqual(moved_aside.read_bytes(), b"source")

    @unittest.skipUnless(os.name == "nt", "Windows share modes")
    def test_locked_source_is_not_lost(self):
        from windows_files import open_entry

        source = self.create_file("foto.JPG", b"source")
        plan = make_plan(self.folder)
        with open_entry(source, directory=False):
            result = execute(plan, "skip", confirmed=True)
        self.assertEqual((result.moved, len(result.errors)), (0, 1))
        self.assertEqual(source.read_bytes(), b"source")

    @unittest.skipUnless(os.name == "nt", "Windows file movement")
    def test_partial_failure_reports_missing_and_permission_denied(self):
        missing = self.create_file("a.jpg")
        denied = self.create_file("b.pdf")
        third = self.create_file("c.zip", b"preserved")
        plan = make_plan(self.folder)
        missing.unlink()
        from windows_files import move_file

        def refuse_one(source, destination, identity):
            if source == denied:
                raise PermissionError("access denied")
            move_file(source, destination, identity)

        with patch("windows_files.move_file", side_effect=refuse_one):
            result = execute(plan, "skip", confirmed=True)
        self.assertEqual((result.moved, result.skipped, len(result.errors)), (1, 0, 2))
        self.assertTrue(denied.is_file())
        self.assertEqual((self.folder / "Archives" / third.name).read_bytes(), b"preserved")

    @unittest.skipUnless(os.name == "nt", "Windows directory junctions")
    def test_category_junction_added_after_preview_cannot_redirect_a_move(self):
        source = self.create_file("foto.JPG", b"source")
        outside = self.folder / "outside"
        outside.mkdir()
        plan = make_plan(self.folder)
        junction = self.folder / "Images"
        subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(junction), str(outside)],
                       check=True, capture_output=True)
        result = execute(plan, "rename", confirmed=True)
        self.assertEqual((result.moved, len(result.errors)), (0, 1))
        self.assertEqual(source.read_bytes(), b"source")
        self.assertEqual(list(outside.iterdir()), [])
        self.assertIn("reparse point", make_plan(self.folder).entries[-1].blocked or "")

    @unittest.skipUnless(os.name == "nt", "Windows link handling")
    def test_source_symlink_is_skipped_when_supported(self):
        target = self.create_file("outside/real.jpg", b"target")
        link = self.folder / "linked.jpg"
        try:
            link.symlink_to(target)
        except OSError as error:
            self.skipTest(f"Symlink creation unavailable: {error}")
        plan = make_plan(self.folder)
        result = execute(plan, "rename", confirmed=True)
        self.assertEqual((result.moved, result.skipped), (0, 1))
        self.assertTrue(link.is_symlink())
        self.assertEqual(target.read_bytes(), b"target")
