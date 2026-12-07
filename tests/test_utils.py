import os
import tempfile
import unittest
from pathlib import Path

from core.utils import create_lock_file, remove_lock_file


class LockFileTests(unittest.TestCase):
    def test_stale_lock_is_replaced(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tynec.lock"
            path.write_text("999999999", encoding="utf-8")

            self.assertTrue(create_lock_file(str(path)))
            self.assertEqual(path.read_text(encoding="utf-8"), str(os.getpid()))
            remove_lock_file(str(path))

    def test_live_lock_blocks_second_instance(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tynec.lock"
            path.write_text(str(os.getpid()), encoding="utf-8")

            self.assertFalse(create_lock_file(str(path)))


if __name__ == "__main__":
    unittest.main()
