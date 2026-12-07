import json
import os
import tempfile
import unittest
from pathlib import Path

from core.config import Config


class ConfigTests(unittest.TestCase):
    def write_config(self, directory, data):
        path = Path(directory) / "config.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def test_load_rejects_tunnel_with_missing_required_field(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_config(
                directory,
                {
                    "refresh_interval_seconds": 120,
                    "tunnels": [{"name": "incomplete"}],
                },
            )
            config = Config(str(path))

            self.assertFalse(config.load())
            self.assertEqual(config.tunnels, [])

    def test_load_rejects_non_positive_refresh_interval(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_config(
                directory,
                {"refresh_interval_seconds": 0, "tunnels": []},
            )
            config = Config(str(path))

            self.assertFalse(config.load())

    def test_save_supports_relative_config_path(self):
        with tempfile.TemporaryDirectory() as directory:
            old_cwd = os.getcwd()
            try:
                os.chdir(directory)
                config = Config("config.json")
                self.assertTrue(config.save())
                self.assertTrue(Path("config.json").exists())
            finally:
                os.chdir(old_cwd)


if __name__ == "__main__":
    unittest.main()
