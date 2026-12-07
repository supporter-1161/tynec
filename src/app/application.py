"""Главный класс TUI-приложения Tynec."""

import asyncio
import logging

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.widgets import DataTable, Footer, Header, RichLog

from core.config import Config
from core.ssh_handler import SSHHandler
from core.state import State
from core.tunnel_manager import TunnelManager
from core.utils import get_logger


class TynecApp(App):
    """Главное TUI-приложение для управления SSH-туннелями."""

    CSS_PATH = "app.css"
    BINDINGS = [
        Binding("space", "toggle_selected", "Start/stop", show=True),
        Binding("f3", "stop_all", "Stop all", show=True),
        Binding("f5", "refresh", "Refresh", show=True),
        Binding("q", "quit_keep", "Quit (keep tunnels)", show=True),
        Binding("ctrl+q", "quit_stop", "Quit (stop tunnels)", show=True),
    ]

    def __init__(self, config_path: str = "~/.config/tynec/config.json"):
        super().__init__()
        self.config_path = config_path
        self.logger = get_logger("TynecApp")
        self.config = Config(config_path)
        self.state = State()
        self.ssh_handler = SSHHandler()
        self.tunnel_manager = TunnelManager(self.config, self.state, self.ssh_handler)
        self.refresh_interval = 120

    def compose(self) -> ComposeResult:
        """Создание элементов интерфейса."""
        yield Header()
        yield DataTable(id="tunnels-table", cursor_type="row", zebra_stripes=True)
        yield RichLog(id="activity-log", wrap=True, markup=False, highlight=False)
        yield Footer()

    async def on_mount(self) -> None:
        """Обработчик запуска приложения."""
        self._write_log("Запуск Tynec")
        if not self.tunnel_manager.load_and_initialize():
            self._write_log(
                "ОШИБКА: не удалось загрузить конфигурацию или состояние",
                logging.ERROR,
            )
            self.notify("Ошибка загрузки конфигурации", title="Tynec", severity="error")
            return

        self.refresh_interval = self.config.refresh_interval_seconds
        self._update_table()
        self._write_log(
            f"Конфигурация загружена: {len(self.config.tunnels)} туннелей; "
            f"обновление каждые {self.refresh_interval} с"
        )
        asyncio.create_task(self._background_refresh())

    async def _background_refresh(self) -> None:
        """Фоновое обновление статусов туннелей."""
        while True:
            try:
                await asyncio.sleep(self.refresh_interval)
                events = self.tunnel_manager.refresh_all_tunnels()
                self.call_after_refresh(self._update_table)
                for event in events:
                    self._write_log(event, logging.ERROR)
                if not events:
                    self._write_log("Статусы туннелей обновлены")
            except asyncio.CancelledError:
                return
            except Exception as error:
                self._write_log(f"ОШИБКА фонового обновления: {error}", logging.ERROR)

    def _write_log(self, message: str, level: int = logging.INFO) -> None:
        """Записать событие в файл и в видимую панель журнала."""
        self.logger.log(level, message)
        if self.is_running:
            self.query_one("#activity-log", RichLog).write(message)

    def _update_table(self) -> None:
        """Обновление таблицы туннелей."""
        table = self.query_one("#tunnels-table", DataTable)
        table.clear(columns=True)
        table.add_columns("Name", "Server", "Local Port", "Remote Port", "Status", "Uptime", "Last Use")

        for tunnel in self.tunnel_manager.get_all_tunnels():
            table.add_row(
                tunnel.name,
                tunnel.server,
                str(tunnel.local_port),
                str(tunnel.remote_port),
                self._get_status_text(tunnel),
                tunnel.get_uptime(),
                tunnel.get_last_used(),
            )

    def _get_status_text(self, tunnel) -> str:
        """Получение текста статуса для отображения."""
        if tunnel.status == "running":
            return "[On]"
        if tunnel.status == "stopped":
            return "[Off]"
        if tunnel.status == "orphaned":
            return "[Orphaned]"
        if tunnel.status == "error":
            return "[Error]"
        return f"[Error: {tunnel.status}]"

    def action_toggle_selected(self) -> None:
        """Запустить или остановить выбранный туннель (Space)."""
        table = self.query_one("#tunnels-table", DataTable)
        row = table.cursor_row
        if row < 0 or row >= table.row_count:
            self._write_log("Space: туннель не выбран")
            self.notify("Сначала выберите туннель", title="Start/stop", severity="warning")
            return

        tunnel_name = str(table.get_cell_at((row, 0)))
        tunnel = self.config.get_tunnel_by_name(tunnel_name)
        if tunnel is None:
            self._write_log(f"Space: туннель не найден в конфигурации: {tunnel_name}")
            return

        if tunnel.status == "running":
            success, message = self.tunnel_manager.stop_tunnel(tunnel_name)
        else:
            success, message = self.tunnel_manager.start_tunnel(tunnel_name)
        self._write_log(message if success else f"ОШИБКА: {message}")
        self._update_table()
        self.notify(message, title="Start/stop", severity="information" if success else "error")

    def action_stop_all(self) -> None:
        """Остановить все работающие туннели (F3)."""
        stopped = 0
        for tunnel in self.tunnel_manager.get_all_tunnels():
            if tunnel.status == "running":
                success, message = self.tunnel_manager.stop_tunnel(tunnel.name)
                self._write_log(message if success else f"ОШИБКА: {message}")
                stopped += int(success)
        self._update_table()
        self._write_log(f"Остановлено туннелей: {stopped}")

    def action_refresh(self) -> None:
        """Обновить статусы туннелей (F5)."""
        events = self.tunnel_manager.refresh_all_tunnels()
        self._update_table()
        for event in events:
            self._write_log(event, logging.ERROR)
        if not events:
            self._write_log("Статусы туннелей обновлены вручную")
        self.notify("Statuses refreshed", title="Refresh")

    def action_quit_keep(self) -> None:
        """Выйти, оставив туннели работать (q)."""
        self._write_log("Выход без остановки туннелей")
        self.exit()

    def action_quit_stop(self) -> None:
        """Выйти и остановить все туннели (Ctrl+Q)."""
        self._write_log("Выход с остановкой всех туннелей")
        self.tunnel_manager.cleanup()
        self.exit()

    async def _exit_and_keep(self) -> None:
        """Совместимый async-обработчик выхода без остановки туннелей."""
        self.action_quit_keep()

    async def _confirm_exit_stop(self) -> None:
        """Остановить все туннели и выйти."""
        self.action_stop_all()
        self.tunnel_manager.cleanup()
        self.exit()

    async def on_key(self, event) -> None:
        """Обработка Ctrl+C для выхода без остановки туннелей."""
        if event.key == "ctrl+c":
            self.action_quit_keep()
