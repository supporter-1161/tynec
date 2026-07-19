"""
Главный экран приложения.
"""
from textual.app import ComposeResult
from textual.containers import Container, Vertical
from textual.widgets import Header, Footer, Table, Button
from ..application import TynecApp


class MainScreen(Container):
    """Главный экран с таблицей туннелей."""
    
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