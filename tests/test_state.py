import json
import os
import tempfile
import unittest
from pathlib import Path

from core.state import State


class StateTests(unittest.TestCase):
    def test_save_supports_relative_state_path(self):
        with tempfile.TemporaryDirectory() as directory:
            old_cwd = os.getcwd()
            try:
                os.chdir(directory)
                state = State("state.json")
                self.assertTrue(state.save())
                self.assertTrue(Path("state.json").exists())
            finally:
                os.chdir(old_cwd)

    def test_load_rejects_malformed_tunnel_without_raising(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.json"
            path.write_text(json.dumps({"tunnels": [{"name": "broken"}]}), encoding="utf-8")
            state = State(str(path))

            self.assertFalse(state.load())
            self.assertEqual(state.tunnels, [])


if __name__ == "__main__":
    unittest.main()
