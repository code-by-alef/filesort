import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


@unittest.skipUnless(os.name == "nt", "Windows desktop interface")
class DesktopTests(unittest.TestCase):
    def setUp(self):
        import tkinter as tk
        from desktop import FolderFlowWindow

        temp = tempfile.TemporaryDirectory(prefix="FolderFlow desktop ")
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.window = FolderFlowWindow(self.root)

    def test_browse_preview_cancel_and_confirm(self):
        source = self.folder / "foto.JPG"
        source.write_bytes(b"source")
        occupied = self.folder / "Images" / source.name
        occupied.parent.mkdir()
        occupied.write_bytes(b"existing")
        with patch("desktop.filedialog.askdirectory", return_value=str(self.folder)):
            self.window.browse()

        row, = self.window.table.get_children()
        self.assertEqual(self.window.table.item(row, "values")[1], "Images/foto_1.JPG")
        self.assertEqual(source.read_bytes(), b"source")
        self.window.policy.set("Use suggested names")
        with patch("desktop.messagebox.askyesno", side_effect=[False, True]) as confirm:
            self.window.organize_button.invoke()
            self.assertTrue(source.exists())
            self.window.organize_button.invoke()
            self.assertEqual(confirm.call_count, 2)

        self.assertEqual(self.window.status.get(), "Moved: 1 · Skipped: 0 · Errors: 0")
        self.assertFalse(source.exists())
        self.assertEqual(occupied.read_bytes(), b"existing")
        self.assertEqual(occupied.with_name("foto_1.JPG").read_bytes(), b"source")
        self.assertTrue(self.window.organize_button.instate(["disabled"]))

    def test_editing_folder_invalidates_the_preview(self):
        (self.folder / "foto.JPG").touch()
        self.window.folder.set(str(self.folder))
        self.window.preview()
        self.assertFalse(self.window.organize_button.instate(["disabled"]))
        self.window.folder.set(str(self.folder / "another folder"))
        self.assertTrue(self.window.organize_button.instate(["disabled"]))
        self.assertFalse(self.window.table.get_children())
