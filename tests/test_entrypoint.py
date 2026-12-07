import subprocess
import sys
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class EntrypointTests(unittest.TestCase):
    def test_version_option_shows_version(self):
        result = subprocess.run(
            [sys.executable, "src/main.py", "--version"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(result.stdout, r"Tynec \d+\.\d+\.\d+")

    def test_script_entrypoint_shows_help(self):
        result = subprocess.run(
            [sys.executable, "src/main.py", "--help"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("SSH Tunnel Manager", result.stdout)
        self.assertIn("--config", result.stdout)


if __name__ == "__main__":
    unittest.main()
