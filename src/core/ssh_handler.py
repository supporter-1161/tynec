"""Обёртка для запуска и остановки SSH-туннелей."""

import os
import signal
import subprocess
import time
from typing import Dict, List, Optional, Tuple

import psutil

from .tunnel import Tunnel


class SSHHandler:
    """Управляет foreground-процессами SSH и их PID."""

    STARTUP_TIMEOUT_SECONDS = 5.0
    STOP_TIMEOUT_SECONDS = 2.0
    KNOCK_TIMEOUT_SECONDS = 10.0

    def __init__(self) -> None:
        self.running_processes: Dict[str, int] = {}
        self._processes: Dict[str, subprocess.Popen] = {}
        self._process_errors: Dict[str, str] = {}

    def start_tunnel(self, tunnel: Tunnel) -> Tuple[bool, str]:
        """Запустить SSH и подтвердить, что локальный forward слушает порт."""
        if tunnel.name in self.running_processes:
            if self.is_tunnel_running(tunnel):
                return False, f"Туннель {tunnel.name} уже запущен"
            self._forget_process(tunnel.name)

        command = self._build_command(tunnel)
        process: Optional[subprocess.Popen] = None
        knock_message = ""
        self._process_errors.pop(tunnel.name, None)

        try:
            knock_ok, knock_message = self._run_knock(tunnel)
            if not knock_ok:
                return self._start_error(tunnel, knock_message)

            process = subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
                start_new_session=True,
            )

            if not self._wait_for_local_forward(process, tunnel.local_port):
                message = self._terminate_failed_start(process)
                if not message:
                    message = (
                        f"локальный SSH-forward на 127.0.0.1:{tunnel.local_port} "
                        "не появился за отведённое время"
                    )
                if knock_message:
                    message = f"{knock_message}; {message}"
                return self._start_error(tunnel, message)

            tunnel.pid = process.pid
            tunnel.start_time = time.time()
            tunnel.last_used = tunnel.start_time
            tunnel.last_error = None
            tunnel.status = "running"
            self.running_processes[tunnel.name] = process.pid
            self._processes[tunnel.name] = process
            return True, (
                f"{knock_message + '; ' if knock_message else ''}"
                f"Туннель {tunnel.name} готов: "
                f"127.0.0.1:{tunnel.local_port} слушает (PID: {process.pid})"
            )
        except OSError as error:
            if process is not None:
                self._terminate_process(process)
            message = str(error)
            if knock_message:
                message = f"{knock_message}; {message}"
            return self._start_error(tunnel, message)

    def reset_tunnel(self, tunnel_name: str) -> None:
        """Остановить и забыть старый runtime туннеля перед повторной попыткой."""
        process = self._processes.get(tunnel_name)
        pid = self.running_processes.get(tunnel_name)
        try:
            if process is not None:
                self._terminate_process(process)
            elif pid is not None:
                self._terminate_pid(pid)
        finally:
            self._forget_process(tunnel_name)

    def stop_tunnel(self, tunnel: Tunnel) -> Tuple[bool, str]:
        """Остановить контролируемый SSH-процесс."""
        pid = self.running_processes.get(tunnel.name)
        process = self._processes.get(tunnel.name)
        if pid is None and process is None:
            return False, f"Туннель {tunnel.name} не запущен"

        try:
            if process is not None:
                self._terminate_process(process)
            elif pid is not None:
                self._terminate_pid(pid)
        except OSError as error:
            return False, f"Ошибка при остановке туннеля: {error}"
        finally:
            self._forget_process(tunnel.name)

        tunnel.status = "stopped"
        tunnel.pid = None
        tunnel.start_time = None
        return True, f"Туннель {tunnel.name} успешно остановлен"

    def adopt_tunnel(self, tunnel: Tunnel) -> bool:
        """Подхватить живой SSH-процесс после перезапуска приложения."""
        if tunnel.pid is None or not tunnel.is_alive():
            return False

        try:
            process = psutil.Process(tunnel.pid)
            command_line = process.cmdline()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return False

        if not command_line:
            return False
        executable = os.path.basename(command_line[0])
        forward = f"{tunnel.local_port}:{tunnel.remote_host}:{tunnel.remote_port}"
        destination = f"{tunnel.ssh_user}@{tunnel.server}"
        if executable not in {"ssh", "ssh.exe"}:
            return False
        if forward not in command_line or destination not in command_line:
            return False

        self.running_processes[tunnel.name] = tunnel.pid
        return True

    def get_process_error(self, tunnel_name: str) -> Optional[str]:
        """Получить причину завершения SSH-процесса, если она известна."""
        process = self._processes.get(tunnel_name)
        if process is not None and process.poll() is not None:
            self._collect_process_error(tunnel_name, process)
        return self._process_errors.get(tunnel_name)

    def _run_knock(self, tunnel: Tunnel) -> Tuple[bool, str]:
        """Отправить TCP-knock перед SSH, если он включён для туннеля."""
        if not tunnel.knock:
            return True, ""

        knock = tunnel.knock
        command = [
            "knock",
            "-d",
            str(knock.get("delay_ms", 300)),
            str(knock["host"]),
            *knock["sequence"],
        ]
        try:
            result = subprocess.run(
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=self.KNOCK_TIMEOUT_SECONDS,
                check=False,
            )
        except FileNotFoundError:
            return False, "утилита knock не найдена в PATH"
        except subprocess.TimeoutExpired:
            return False, "knock превысил таймаут"
        except OSError as error:
            return False, f"не удалось запустить knock: {error}"

        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "").strip()
            return False, f"knock завершился с кодом {result.returncode}: {detail}".rstrip(": ")

        wait_after_ms = knock.get("wait_after_ms", 1000)
        if wait_after_ms:
            time.sleep(wait_after_ms / 1000)
        return True, "knock-последовательность отправлена"

    def _build_command(self, tunnel: Tunnel) -> List[str]:
        command = ["ssh"]
        if tunnel.ssh_port != 22:
            command.extend(["-p", str(tunnel.ssh_port)])
        if tunnel.ssh_key:
            command.extend(["-i", os.path.expanduser(tunnel.ssh_key)])

        command.extend(
            [
                "-o",
                "StrictHostKeyChecking=accept-new",
                "-o",
                "ExitOnForwardFailure=yes",
                "-o",
                "ConnectTimeout=10",
                "-L",
                f"{tunnel.local_port}:{tunnel.remote_host}:{tunnel.remote_port}",
                "-N",
                f"{tunnel.ssh_user}@{tunnel.server}",
            ]
        )
        return command

    def _wait_for_local_forward(self, process: subprocess.Popen, local_port: int) -> bool:
        """Ждать, пока локальный TCP-порт начнёт слушать, без подключения к remote service."""
        deadline = time.monotonic() + self.STARTUP_TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            if process.poll() is not None:
                return False
            try:
                listening = any(
                    connection.status == psutil.CONN_LISTEN
                    and connection.laddr
                    and connection.laddr.port == local_port
                    for connection in psutil.net_connections(kind="tcp")
                )
            except psutil.Error:
                listening = False
            if listening:
                return True
            time.sleep(0.05)
        return False

    def _terminate_failed_start(self, process: subprocess.Popen) -> str:
        """Остановить неготовый SSH и вернуть его stderr."""
        if process.poll() is None:
            self._terminate_process(process)
        else:
            self._collect_process_error("__failed_start__", process)
        return self._process_errors.pop("__failed_start__", "")

    def _start_error(self, tunnel: Tunnel, message: str) -> Tuple[bool, str]:
        tunnel.status = "error"
        tunnel.pid = None
        tunnel.start_time = None
        tunnel.last_error = message
        return False, f"Ошибка запуска туннеля {tunnel.name}: {message}"

    def _collect_process_error(self, tunnel_name: str, process: subprocess.Popen) -> None:
        _, stderr = process.communicate()
        message = (stderr or "").strip()
        if not message:
            message = f"SSH-процесс завершился с кодом {process.returncode}"
        self._process_errors[tunnel_name] = message

    def _terminate_process(self, process: subprocess.Popen) -> None:
        if process.poll() is not None:
            process.communicate()
            return

        try:
            process.terminate()
            process.wait(timeout=self.STOP_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=self.STOP_TIMEOUT_SECONDS)
        finally:
            process.communicate()

    def _terminate_pid(self, pid: int) -> None:
        try:
            os.kill(pid, signal.SIGTERM)
            deadline = time.monotonic() + self.STOP_TIMEOUT_SECONDS
            while self._is_process_alive(pid) and time.monotonic() < deadline:
                time.sleep(0.05)
            if self._is_process_alive(pid):
                os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            return

    def _forget_process(self, tunnel_name: str) -> None:
        self.running_processes.pop(tunnel_name, None)
        self._processes.pop(tunnel_name, None)
        self._process_errors.pop(tunnel_name, None)

    def _is_process_alive(self, pid: int) -> bool:
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False

    def is_tunnel_running(self, tunnel: Tunnel) -> bool:
        """Проверить, жив ли контролируемый процесс туннеля."""
        process = self._processes.get(tunnel.name)
        if process is not None:
            if process.poll() is None:
                return True
            self._collect_process_error(tunnel.name, process)
            return False

        pid = self.running_processes.get(tunnel.name)
        return pid is not None and self._is_process_alive(pid)

    def cleanup(self) -> None:
        """Остановить все процессы, запущенные этим обработчиком."""
        for name in list(self.running_processes):
            tunnel = Tunnel(
                name=name,
                server="",
                local_port=1,
                remote_host="127.0.0.1",
                remote_port=1,
                ssh_user="",
            )
            self.stop_tunnel(tunnel)
