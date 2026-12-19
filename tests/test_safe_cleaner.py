import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import BonyaCleaner_uncompiled as cleaner


class SafeCleanerTests(unittest.TestCase):
    def test_missing_local_app_data_disables_cleaning(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(cleaner.get_safe_temp_directory())

    def test_only_local_app_data_temp_is_allowed(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory) / "Local"
            temp = base / "Temp"
            temp.mkdir(parents=True)
            with patch.dict(os.environ, {"LOCALAPPDATA": str(base)}, clear=True):
                self.assertEqual(cleaner.get_safe_temp_directory(), temp.resolve())

    def test_scan_finds_old_regular_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            old_file = root / "old.tmp"
            old_file.write_bytes(b"temporary")
            os.utime(old_file, (1, 1))
            result = cleaner.scan_directory(root, 1)
            self.assertIn(old_file, result.files)
            self.assertEqual(result.total_bytes, 9)

    def test_clean_removes_only_selected_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "target.tmp"
            keep = root / "keep.txt"
            target.write_bytes(b"remove")
            keep.write_bytes(b"keep")
            result = cleaner.clean_files(root, [target])
            self.assertFalse(target.exists())
            self.assertTrue(keep.exists())
            self.assertEqual(result.deleted, 1)
            self.assertEqual(result.freed_bytes, 6)


if __name__ == "__main__":
    unittest.main()
