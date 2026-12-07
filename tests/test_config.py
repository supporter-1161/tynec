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

    def test_load_preserves_tcp_knock_configuration(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_config(
                directory,
                {
                    "refresh_interval_seconds": 60,
                    "tunnels": [
                        {
                            "name": "knocked",
                            "server": "myvps1",
                            "local_port": 8081,
                            "remote_host": "127.0.0.1",
                            "remote_port": 8080,
                            "ssh_user": "revisor",
                            "ssh_port": 35626,
                            "knock": {
                                "host": "91.186.200.98",
                                "sequence": [
                                    "29246:tcp",
                                    "50342:tcp",
                                    "49821:tcp",
                                ],
                                "delay_ms": 300,
                                "wait_after_ms": 1000,
                            },
                        }
                    ],
                },
            )
            config = Config(str(path))

            self.assertTrue(config.load())
            self.assertEqual(config.tunnels[0].knock["host"], "91.186.200.98")
            self.assertEqual(config.tunnels[0].knock["sequence"][0], "29246:tcp")

    def test_load_rejects_udp_knock_sequence(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_config(
                directory,
                {
                    "refresh_interval_seconds": 60,
                    "tunnels": [
                        {
                            "name": "bad-knock",
                            "server": "myvps1",
                            "local_port": 8081,
                            "remote_host": "127.0.0.1",
                            "remote_port": 8080,
                            "ssh_user": "revisor",
                            "knock": {
                                "host": "91.186.200.98",
                                "sequence": ["29246:udp"],
                            },
                        }
                    ],
                },
            )
            config = Config(str(path))

            self.assertFalse(config.load())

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
