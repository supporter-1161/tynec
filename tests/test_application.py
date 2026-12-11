import asyncio
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock

from app.application import TynecApp
from core.config import Config
from core.ssh_handler import SSHHandler
from core.state import State
from core.tunnel import Tunnel
from core.tunnel_manager import TunnelManager


class ApplicationTests(unittest.TestCase):
    def test_tui_mounts_with_empty_configuration(self):
        async def run_app():
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                config_path = root / "config.json"
                state_path = root / "state.json"
                config_path.write_text(
                    json.dumps({"refresh_interval_seconds": 3600, "tunnels": []}),
                    encoding="utf-8",
                )
                config = Config(str(config_path))
                state = State(str(state_path))
                app = TynecApp(str(config_path))
                app.config = config
                app.state = state
                app.tunnel_manager = TunnelManager(config, state, SSHHandler())

                async with app.run_test() as pilot:
                    await pilot.pause()
                    table = app.query_one("#tunnels-table")
                    self.assertEqual(table.row_count, 0)
                    self.assertEqual(len(table.columns), 7)
                    self.assertGreaterEqual(len(app.query_one("#activity-log").lines), 2)

        asyncio.run(run_app())

    def test_space_starts_selected_stopped_tunnel(self):
        async def run_app():
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "config.json"
                path.write_text(
                    json.dumps({"refresh_interval_seconds": 3600, "tunnels": []}),
                    encoding="utf-8",
                )
                tunnel = Tunnel("demo", "example.test", 18080, "127.0.0.1", 8080, "alice")
                manager = Mock()
                manager.load_and_initialize.return_value = True
                manager.get_all_tunnels.return_value = [tunnel]
                manager.start_tunnel.return_value = (True, "started")
                app = TynecApp(str(path))
                app.config = Config(str(path))
                app.config.get_tunnel_by_name = Mock(return_value=tunnel)
                app.tunnel_manager = manager

                async with app.run_test() as pilot:
                    await pilot.pause()
                    await pilot.press("space")
                    await pilot.pause(0.2)
                    manager.start_tunnel.assert_called_once_with("demo")

        asyncio.run(run_app())

    def test_space_does_not_block_while_tunnel_starts(self):
        async def run_app():
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "config.json"
                path.write_text(
                    json.dumps({"refresh_interval_seconds": 3600, "tunnels": []}),
                    encoding="utf-8",
                )
                tunnel = Tunnel("slow", "example.test", 18080, "127.0.0.1", 8080, "alice")
                manager = Mock()
                manager.load_and_initialize.return_value = True
                manager.get_all_tunnels.return_value = [tunnel]
                manager.start_tunnel.side_effect = lambda name: (time.sleep(0.5) or (True, "started"))
                app = TynecApp(str(path))
                app.config = Config(str(path))
                app.config.get_tunnel_by_name = Mock(return_value=tunnel)
                app.tunnel_manager = manager

                async with app.run_test() as pilot:
                    await pilot.pause()
                    started_at = time.monotonic()
                    await pilot.press("space")
                    self.assertLess(time.monotonic() - started_at, 0.3)
                    self.assertEqual(tunnel.status, "connecting")
                    await pilot.pause(0.7)
                    manager.start_tunnel.assert_called_once_with("slow")

        asyncio.run(run_app())

    def test_space_retries_error_tunnel(self):
        async def run_app():
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "config.json"
                path.write_text(
                    json.dumps({"refresh_interval_seconds": 3600, "tunnels": []}),
                    encoding="utf-8",
                )
                tunnel = Tunnel("broken", "example.test", 18080, "127.0.0.1", 8080, "alice")
                tunnel.status = "error"
                tunnel.last_error = "VPN was disconnected"
                manager = Mock()
                manager.load_and_initialize.return_value = True
                manager.get_all_tunnels.return_value = [tunnel]
                manager.start_tunnel.return_value = (True, "restarted")
                app = TynecApp(str(path))
                app.config = Config(str(path))
                app.config.get_tunnel_by_name = Mock(return_value=tunnel)
                app.tunnel_manager = manager

                async with app.run_test() as pilot:
                    await pilot.pause()
                    await pilot.press("space")
                    await pilot.pause(0.2)
                    manager.start_tunnel.assert_called_once_with("broken")

        asyncio.run(run_app())

    def test_error_status_is_compact(self):
        app = TynecApp()
        tunnel = Tunnel("demo", "example.test", 18080, "127.0.0.1", 8080, "alice")
        tunnel.status = "error"
        tunnel.last_error = "very long SSH diagnostic that belongs in the log"
        self.assertEqual(app._get_status_text(tunnel), "[D Error]")

    def test_status_includes_access_mode_marker(self):
        app = TynecApp()
        direct = Tunnel("direct", "example.test", 18080, "127.0.0.1", 8080, "alice")
        knocked = Tunnel("knocked", "example.test", 18081, "127.0.0.1", 8080, "alice")
        knocked.knock = {"host": "91.186.200.98", "sequence": ["29246:tcp"]}
        self.assertEqual(app._get_status_text(direct), "[D Off]")
        self.assertEqual(app._get_status_text(knocked), "[K Off]")
        direct.status = "error"
        knocked.status = "running"
        self.assertEqual(app._get_status_text(direct), "[D Error]")
        self.assertEqual(app._get_status_text(knocked), "[K On]")

    def test_ctrl_q_stops_tunnels_and_exits(self):
        app = TynecApp()
        manager = Mock()
        app.tunnel_manager = manager
        app.exit = Mock()
        app.action_quit_stop()
        manager.cleanup.assert_called_once_with()
        app.exit.assert_called_once()

    def test_ctrl_q_binding_stops_tunnels_and_exits(self):
        async def run_app():
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "config.json"
                path.write_text(
                    json.dumps({"refresh_interval_seconds": 3600, "tunnels": []}),
                    encoding="utf-8",
                )
                app = TynecApp(str(path))
                manager = Mock()
                manager.load_and_initialize.return_value = True
                manager.get_all_tunnels.return_value = []
                app.tunnel_manager = manager

                async with app.run_test() as pilot:
                    await pilot.pause()
                    await pilot.press("ctrl+q")
                    manager.cleanup.assert_called_once_with()

        asyncio.run(run_app())

    def test_quit_keep_does_not_stop_tunnels(self):
        app = TynecApp()
        manager = Mock()
        app.tunnel_manager = manager
        app.exit = Mock()
        asyncio.run(app._exit_and_keep())
        manager.cleanup.assert_not_called()
        app.exit.assert_called_once()

    def test_no_action_buttons_are_rendered(self):
        async def run_app():
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "config.json"
                path.write_text(
                    json.dumps({"refresh_interval_seconds": 3600, "tunnels": []}),
                    encoding="utf-8",
                )
                app = TynecApp(str(path))
                async with app.run_test() as pilot:
                    await pilot.pause()
                    self.assertEqual(len(app.query("Button")), 0)

        asyncio.run(run_app())


if __name__ == "__main__":
    unittest.main()
