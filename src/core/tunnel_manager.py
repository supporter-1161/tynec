"""Координация конфигурации, состояния и SSH-туннелей."""

from typing import List, Tuple

from .config import Config
from .ssh_handler import SSHHandler
from .state import State
from .tunnel import Tunnel


class TunnelManager:
    """Класс для управления туннелями."""

    def __init__(self, config: Config, state: State, ssh_handler: SSHHandler):
        self.config = config
        self.state = state
        self.ssh_handler = ssh_handler

    def load_and_initialize(self) -> bool:
        """Загрузить конфигурацию, состояние и восстановить живые туннели."""
        if not self.config.load() or not self.state.load():
            return False

        self._detect_orphaned_processes()
        self._restore_tunnels()
        self.state.save()
        return True

    def _detect_orphaned_processes(self) -> None:
        """Пометить живые записи, которых больше нет в конфигурации."""
        for state_tunnel in self.state.tunnels[:]:
            if self.config.get_tunnel_by_name(state_tunnel.name):
                continue
            if state_tunnel.is_alive():
                state_tunnel.status = "orphaned"
            else:
                self.state.tunnels.remove(state_tunnel)

    def _restore_tunnels(self) -> None:
        """Перенести runtime-состояние из state в объекты конфигурации."""
        for tunnel in self.config.tunnels:
            saved = self.state.get_tunnel_by_name(tunnel.name)
            if saved is None:
                continue

            if saved.status == "running" and self.ssh_handler.adopt_tunnel(saved):
                tunnel.status = "running"
                tunnel.pid = saved.pid
                tunnel.start_time = saved.start_time
                tunnel.last_used = saved.last_used
                tunnel.last_error = saved.last_error
            else:
                self._mark_stopped(tunnel)
                tunnel.last_used = saved.last_used
                tunnel.last_error = saved.last_error

            self.state.add_or_update_tunnel(tunnel)

    @staticmethod
    def _mark_error(tunnel: Tunnel, message: str) -> None:
        tunnel.status = "error"
        tunnel.pid = None
        tunnel.start_time = None
        tunnel.last_error = message

    @staticmethod
    def _mark_stopped(tunnel: Tunnel) -> None:
        tunnel.status = "stopped"
        tunnel.pid = None
        tunnel.start_time = None
        tunnel.last_error = None

    def start_tunnel(self, tunnel_name: str) -> Tuple[bool, str]:
        """Запустить туннель по имени."""
        tunnel = self.config.get_tunnel_by_name(tunnel_name)
        if tunnel is None:
            return False, f"Туннель {tunnel_name} не найден"

        if tunnel.status == "running" and self.ssh_handler.is_tunnel_running(tunnel):
            return False, f"Туннель {tunnel_name} уже запущен"
        if tunnel.status == "running":
            self.ssh_handler.reset_tunnel(tunnel_name)
            self._mark_stopped(tunnel)
        else:
            self.ssh_handler.reset_tunnel(tunnel_name)
            tunnel.pid = None
            tunnel.start_time = None
            tunnel.last_error = None

        success, message = self.ssh_handler.start_tunnel(tunnel)
        self.state.add_or_update_tunnel(tunnel)
        self.state.save()
        return success, message

    def stop_tunnel(self, tunnel_name: str) -> Tuple[bool, str]:
        """Остановить туннель по имени."""
        tunnel = self.config.get_tunnel_by_name(tunnel_name)
        if tunnel is None:
            return False, f"Туннель {tunnel_name} не найден"
        if tunnel.status != "running":
            return False, f"Туннель {tunnel_name} не запущен"

        success, message = self.ssh_handler.stop_tunnel(tunnel)
        if success:
            self.state.add_or_update_tunnel(tunnel)
            self.state.save()
        return success, message

    def refresh_all_tunnels(self) -> List[str]:
        """Обновить статусы и вернуть сообщения о найденных сбоях."""
        events: List[str] = []
        for tunnel in self.config.tunnels:
            if tunnel.status == "running" and not self.ssh_handler.is_tunnel_running(tunnel):
                reason = self.ssh_handler.get_process_error(tunnel.name)
                reason = reason or "SSH-процесс завершился без сообщения об ошибке"
                self.ssh_handler.reset_tunnel(tunnel.name)
                self._mark_error(tunnel, reason)
                events.append(f"ОШИБКА: туннель {tunnel.name} отключился: {reason}")
            self.state.add_or_update_tunnel(tunnel)
        self.state.save()
        return events

    def get_all_tunnels(self) -> List[Tunnel]:
        """Получить все туннели из конфигурации."""
        return self.config.tunnels

    def update_tunnel_status(self, tunnel_name: str) -> None:
        """Обновить статус одного туннеля."""
        tunnel = self.config.get_tunnel_by_name(tunnel_name)
        if tunnel and tunnel.status == "running":
            if not self.ssh_handler.is_tunnel_running(tunnel):
                reason = self.ssh_handler.get_process_error(tunnel.name)
                self.ssh_handler.reset_tunnel(tunnel.name)
                self._mark_error(tunnel, reason or "SSH-процесс завершился без сообщения об ошибке")
                self.state.add_or_update_tunnel(tunnel)
                self.state.save()

    def cleanup(self) -> None:
        """Остановить процессы, запущенные приложением."""
        self.ssh_handler.cleanup()
