import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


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

    def run_cli(self, *arguments):
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPT), *map(str, arguments)],
            capture_output=True,
            text=True,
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
        self.assertIn("Option: replace the existing file.", result.stdout)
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
