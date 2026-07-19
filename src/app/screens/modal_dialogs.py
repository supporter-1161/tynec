"""
Модальные диалоги для приложения.
"""
from textual.app import ComposeResult
from textual.containers import Container
from textual.widgets import Button, Label


class ConfirmationDialog(Container):
    """Диалог подтверждения."""
    
    def __init__(self, message: str, on_confirm, on_cancel):
        super().__init__()
        self.message = message
        self.on_confirm = on_confirm
        self.on_cancel = on_cancel
    
    def compose(self) -> ComposeResult:
        """Создание элементов интерфейса."""
        yield Label(self.message)
        with Container():
            yield Button("OK", id="confirm")
            yield Button("Cancel", id="cancel")


class ErrorDialog(Container):
    """Диалог ошибки."""
    
    def __init__(self, message: str):
        super().__init__()
        self.message = message
    
    def compose(self) -> ComposeResult:
        """Создание элементов интерфейса."""
        yield Label(f"Ошибка: {self.message}")
        yield Button("OK", id="ok")