import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from core.ssh_handler import SSHHandler
from core.tunnel import Tunnel


class SSHHandlerTests(unittest.TestCase):
    def make_tunnel(self, name="demo", local_port=18080):
        return Tunnel(
            name=name,
            server="example.test",
            local_port=local_port,
            remote_host="127.0.0.1",
            remote_port=8080,
            ssh_user="alice",
        )

    def write_fake_ssh(self, root, opens_forward=True, args_file=None):
        fake_ssh = root / "ssh"
        if opens_forward:
            record_args = ""
            if args_file is not None:
                record_args = (
                    f"from pathlib import Path\n"
                    f"Path({str(args_file)!r}).write_text('\\n'.join(sys.argv[1:]))\n"
                )
            fake_ssh.write_text(
                f"#!{sys.executable}\n"
                "import signal, socket, sys, time\n"
                f"{record_args}"
                "forward = sys.argv[sys.argv.index('-L') + 1]\n"
                "port = int(forward.split(':', 1)[0])\n"
                "listener = socket.socket()\n"
                "listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)\n"
                "listener.bind(('127.0.0.1', port))\n"
                "listener.listen(5)\n"
                "def stop(*args):\n"
                "    listener.close()\n"
                "    raise SystemExit(0)\n"
                "signal.signal(signal.SIGTERM, stop)\n"
                "signal.signal(signal.SIGINT, stop)\n"
                "listener.settimeout(0.1)\n"
                "while True:\n"
                "    try:\n"
                "        connection, _ = listener.accept()\n"
                "        connection.close()\n"
                "    except socket.timeout:\n"
                "        pass\n",
                encoding="utf-8",
            )
        else:
            fake_ssh.write_text(
                "#!/bin/sh\n"
                "trap 'exit 0' TERM INT\n"
                "while :; do sleep 1; done\n",
                encoding="utf-8",
            )
        fake_ssh.chmod(0o755)
        return fake_ssh

    def test_start_and_stop_track_ready_foreground_ssh_process(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            args_file = root / "args"
            self.write_fake_ssh(root, args_file=args_file)
            tunnel = self.make_tunnel()
            handler = SSHHandler()

            with patch.dict(os.environ, {"PATH": f"{root}{os.pathsep}{os.environ['PATH']}"}):
                started, start_message = handler.start_tunnel(tunnel)
                self.assertTrue(started, start_message)
                self.assertEqual(tunnel.status, "running")
                self.assertIn(tunnel.name, handler.running_processes)

                arguments = args_file.read_text(encoding="utf-8").splitlines()
                self.assertNotIn("-f", arguments)
                self.assertIn("-N", arguments)
                self.assertIn("18080:127.0.0.1:8080", arguments)

                stopped, stop_message = handler.stop_tunnel(tunnel)
                self.assertTrue(stopped, stop_message)
                self.assertEqual(tunnel.status, "stopped")
                self.assertNotIn(tunnel.name, handler.running_processes)

    def test_knock_sequence_is_sent_before_ssh(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            knock_args = root / "knock-args"
            self.write_fake_ssh(root)
            fake_knock = root / "knock"
            fake_knock.write_text(
                f"#!{sys.executable}\n"
                "import pathlib, sys\n"
                f"pathlib.Path({str(knock_args)!r}).write_text('\\n'.join(sys.argv[1:]))\n",
                encoding="utf-8",
            )
            fake_knock.chmod(0o755)
            tunnel = self.make_tunnel()
            tunnel.knock = {
                "host": "91.186.200.98",
                "sequence": ["29246:tcp", "50342:tcp"],
                "delay_ms": 300,
                "wait_after_ms": 0,
            }
            handler = SSHHandler()

            with patch.dict(os.environ, {"PATH": f"{root}{os.pathsep}{os.environ['PATH']}"}):
                started, message = handler.start_tunnel(tunnel)
                self.assertTrue(started, message)
                handler.stop_tunnel(tunnel)

            self.assertEqual(
                knock_args.read_text(encoding="utf-8").splitlines(),
                ["-d", "300", "91.186.200.98", "29246:tcp", "50342:tcp"],
            )

    def test_reset_tunnel_clears_dead_process_bookkeeping(self):
        handler = SSHHandler()
        process = Mock()
        process.poll.return_value = 255
        process.communicate.return_value = ("", "network down")
        handler.running_processes["demo"] = 12345
        handler._processes["demo"] = process
        handler._process_errors["demo"] = "network down"

        handler.reset_tunnel("demo")

        self.assertNotIn("demo", handler.running_processes)
        self.assertNotIn("demo", handler._processes)
        self.assertNotIn("demo", handler._process_errors)
        process.communicate.assert_called_once_with()

    def test_start_fails_when_ssh_process_lives_without_local_forward(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_fake_ssh(root, opens_forward=False)
            tunnel = self.make_tunnel(local_port=18081)
            handler = SSHHandler()

            with patch.dict(os.environ, {"PATH": f"{root}{os.pathsep}{os.environ['PATH']}"}):
                started, message = handler.start_tunnel(tunnel)

            self.assertFalse(started)
            self.assertEqual(tunnel.status, "error")
            self.assertIn("локальный SSH-forward", message)
            self.assertNotIn(tunnel.name, handler.running_processes)

    def test_failed_ssh_after_knock_mentions_both_stages(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            knock_args = root / "knock-args"
            self.write_fake_ssh(root, opens_forward=False)
            fake_knock = root / "knock"
            fake_knock.write_text(
                f"#!{sys.executable}\n"
                "import pathlib\n"
                f"pathlib.Path({str(knock_args)!r}).write_text('ok')\n",
                encoding="utf-8",
            )
            fake_knock.chmod(0o755)
            tunnel = self.make_tunnel(local_port=18082)
            tunnel.knock = {
                "host": "91.186.200.98",
                "sequence": ["29246:tcp"],
                "wait_after_ms": 0,
            }
            handler = SSHHandler()
            handler.STARTUP_TIMEOUT_SECONDS = 0.2

            with patch.dict(os.environ, {"PATH": f"{root}{os.pathsep}{os.environ['PATH']}"}):
                started, message = handler.start_tunnel(tunnel)

            self.assertFalse(started)
            self.assertIn("knock-последовательность отправлена", message)
            self.assertIn("локальный SSH-forward", message)


if __name__ == "__main__":
    unittest.main()
