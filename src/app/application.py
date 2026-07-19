"""
Главный класс TUI приложения.
"""
import asyncio
import sys
from textual.app import App, ComposeResult
from textual.containers import Container, Vertical
from textual.widgets import Header, Footer, Button
# Table может быть в другом месте в newer версиях textual
try:
    from textual.widgets import Table
except ImportError:
    # Попробуем альтернативный импорт для newer версий
    try:
        from textual.widgets import DataTable as Table
    except ImportError:
        # Если не удалось импортировать, создадим заглушку
        class Table:
            def __init__(self, *args, **kwargs):
                pass
            def clear(self, columns=True):
                pass
            def add_column(self, *args, **kwargs):
                pass
            def add_row(self, *args, **kwargs):
                pass
from textual import events
from ..core.config import Config
from ..core.state import State
from ..core.ssh_handler import SSHHandler
from ..core.tunnel_manager import TunnelManager
from ..core.utils import setup_logging, get_logger


class TynecApp(App):
    """Главное TUI приложение для управления SSH туннелями."""
    
    CSS_PATH = "app.css"
    
    def __init__(self, config_path: str = "~/.config/tynec/config.json"):
        super().__init__()
        self.config_path = config_path
        self.logger = get_logger("TynecApp")
        
        # Инициализация компонентов
        self.config = Config(config_path)
        self.state = State()
        self.ssh_handler = SSHHandler()
        self.tunnel_manager = TunnelManager(self.config, self.state, self.ssh_handler)
        
        # Состояние приложения
        self.refresh_interval = 120  # По умолчанию
        
    def compose(self) -> ComposeResult:
        """Создание элементов интерфейса."""
        yield Header()
        with Container():
            yield Table(id="tunnels-table")
        with Vertical():
            yield Button("Stop All", id="stop-all")
            yield Button("Exit and Keep Tunnels", id="exit-keep")
            yield Button("Exit and Stop Tunnels", id="exit-stop")
        yield Footer()
    
    async def on_mount(self) -> None:
        """Обработчик события запуска приложения."""
        self.logger.info("Запуск приложения Tynec")
        
        # Загружаем конфигурацию и состояние
        if not self.tunnel_manager.load_and_initialize():
            self.logger.error("Ошибка загрузки конфигурации или состояния")
            await self._show_error("Ошибка загрузки конфигурации")
            return
            
        # Обновляем интервал обновления из конфига
        self.refresh_interval = self.config.refresh_interval_seconds
        
        # Отображаем таблицу туннелей
        self._update_table()
        
        # Запускаем фоновое обновление статусов
        asyncio.create_task(self._background_refresh())
    
    async def _background_refresh(self) -> None:
        """Фоновое обновление статусов туннелей."""
        while True:
            try:
                await asyncio.sleep(self.refresh_interval)
                self.tunnel_manager.refresh_all_tunnels()
                self.call_after_refresh(self._update_table)
            except Exception as e:
                self.logger.error(f"Ошибка фонового обновления: {e}")
    
    def _update_table(self) -> None:
        """Обновление таблицы туннелей."""
        table = self.query_one("#tunnels-table", Table)
        table.clear(columns=True)
        
        # Добавляем колонки
        table.add_column("Name")
        table.add_column("Server")
        table.add_column("Local Port")
        table.add_column("Remote Port")
        table.add_column("Status")
        table.add_column("Uptime")
        table.add_column("Last Use")
        
        # Добавляем строки для каждого туннеля
        for tunnel in self.tunnel_manager.get_all_tunnels():
            status = self._get_status_text(tunnel)
            uptime = tunnel.get_uptime()
            last_used = tunnel.get_last_used()
            
            table.add_row(
                tunnel.name,
                tunnel.server,
                str(tunnel.local_port),
                str(tunnel.remote_port),
                status,
                uptime,
                last_used
            )
    
    def _get_status_text(self, tunnel) -> str:
        """Получение текста статуса для отображения."""
        if tunnel.status == "running":
            return "[On]"
        elif tunnel.status == "stopped":
            return "[Off]"
        elif tunnel.status == "orphaned":
            return "[Orphaned]"
        else:
            return f"[Error: {tunnel.status}]"
    
    async def on_button_pressed(self, event: Button.Pressed) -> None:
        """Обработчик нажатий кнопок."""
        button = event.button
        
        if button.id == "stop-all":
            await self._confirm_stop_all()
        elif button.id == "exit-keep":
            await self._exit_and_keep()
        elif button.id == "exit-stop":
            await self._confirm_exit_stop()
    
    async def _confirm_stop_all(self) -> None:
        """Подтверждение остановки всех туннелей."""
        # В реальной реализации здесь будет модальное окно
        # Для тестирования просто останавливаем все
        for tunnel in self.tunnel_manager.get_all_tunnels():
            if tunnel.status == "running":
                success, message = self.tunnel_manager.stop_tunnel(tunnel.name)
                self.logger.info(message)
        
        self._update_table()
    
    async def _exit_and_keep(self) -> None:
        """Выход с сохранением туннелей."""
        self.tunnel_manager.cleanup()
        self.exit()
    
    async def _confirm_exit_stop(self) -> None:
        """Подтверждение остановки всех туннелей перед выходом."""
        # В реальной реализации здесь будет модальное окно
        # Для тестирования просто останавливаем все и выходим
        for tunnel in self.tunnel_manager.get_all_tunnels():
            if tunnel.status == "running":
                success, message = self.tunnel_manager.stop_tunnel(tunnel.name)
                self.logger.info(message)
        
        self.tunnel_manager.cleanup()
        self.exit()
    
    async def on_key(self, event: events.Key) -> None:
        """Обработчик нажатий клавиш."""
        if event.key in ("q", "Q", "ctrl+c"):
            await self._exit_and_keep()