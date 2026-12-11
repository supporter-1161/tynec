import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock

from core.config import Config
from core.ssh_handler import SSHHandler
from core.state import State
from core.tunnel import Tunnel
from core.tunnel_manager import TunnelManager


class TunnelManagerTests(unittest.TestCase):
    def test_initialize_restores_running_state_into_config_tunnel(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config_path = root / "config.json"
            state_path = root / "state.json"
            tunnel_data = {
                "name": "demo",
                "server": "example.test",
                "local_port": 18080,
                "remote_host": "127.0.0.1",
                "remote_port": 8080,
                "ssh_user": "alice",
            }
            config_path.write_text(
                json.dumps({"refresh_interval_seconds": 120, "tunnels": [tunnel_data]}),
                encoding="utf-8",
            )

            state_tunnel = Tunnel.from_dict(
                {
                    **tunnel_data,
                    "status": "running",
                    "pid": os.getpid(),
                    "start_time": time.time() - 10,
                }
            )
            state = State(str(state_path))
            state.tunnels = [state_tunnel]
            self.assertTrue(state.save())
            config = Config(str(config_path))
            ssh_handler = Mock(spec=SSHHandler)
            ssh_handler.adopt_tunnel.return_value = True
            manager = TunnelManager(config, state, ssh_handler)

            self.assertTrue(manager.load_and_initialize())
            restored = config.get_tunnel_by_name("demo")
            self.assertIsNotNone(restored)
            self.assertEqual(restored.status, "running")
            self.assertEqual(restored.pid, os.getpid())

    def test_restore_preserves_last_used_when_tunnel_is_stopped(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config_path = root / "config.json"
            state_path = root / "state.json"
            tunnel_data = {
                "name": "demo",
                "server": "example.test",
                "local_port": 18080,
                "remote_host": "127.0.0.1",
                "remote_port": 8080,
                "ssh_user": "alice",
            }
            config_path.write_text(
                json.dumps({"refresh_interval_seconds": 120, "tunnels": [tunnel_data]}),
                encoding="utf-8",
            )
            last_used = time.time() - 86400
            state_tunnel = Tunnel.from_dict(
                {
                    **tunnel_data,
                    "status": "stopped",
                    "last_used": last_used,
                }
            )
            state = State(str(state_path))
            state.tunnels = [state_tunnel]
            state.save()
            config = Config(str(config_path))
            manager = TunnelManager(config, state, Mock(spec=SSHHandler))

            self.assertTrue(manager.load_and_initialize())
            self.assertEqual(config.tunnels[0].last_used, last_used)

    def test_start_from_error_resets_stale_runtime_before_retry(self):
        tunnel = Tunnel(
            name="demo",
            server="example.test",
            local_port=18080,
            remote_host="127.0.0.1",
            remote_port=8080,
            ssh_user="alice",
        )
        tunnel.status = "error"
        tunnel.last_error = "VPN was disconnected"
        config = Mock(spec=Config)
        config.get_tunnel_by_name.return_value = tunnel
        state = Mock(spec=State)
        ssh_handler = Mock(spec=SSHHandler)
        ssh_handler.start_tunnel.return_value = (True, "restarted")
        manager = TunnelManager(config, state, ssh_handler)

        result = manager.start_tunnel("demo")

        self.assertEqual(result, (True, "restarted"))
        ssh_handler.reset_tunnel.assert_called_once_with("demo")
        ssh_handler.start_tunnel.assert_called_once_with(tunnel)

    def test_refresh_cleans_dead_runtime_before_marking_error(self):
        tunnel = Tunnel(
            name="demo",
            server="example.test",
            local_port=18080,
            remote_host="127.0.0.1",
            remote_port=8080,
            ssh_user="alice",
        )
        tunnel.status = "running"
        config = Mock(spec=Config)
        config.tunnels = [tunnel]
        state = Mock(spec=State)
        ssh_handler = Mock(spec=SSHHandler)
        ssh_handler.is_tunnel_running.return_value = False
        ssh_handler.get_process_error.return_value = "Connection timed out"
        manager = TunnelManager(config, state, ssh_handler)

        events = manager.refresh_all_tunnels()

        ssh_handler.reset_tunnel.assert_called_once_with("demo")
        self.assertEqual(tunnel.status, "error")
        self.assertEqual(tunnel.last_error, "Connection timed out")
        self.assertEqual(events, ["ОШИБКА: туннель demo отключился: Connection timed out"])
        state.add_or_update_tunnel.assert_called_once_with(tunnel)
        state.save.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
