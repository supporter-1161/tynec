"""
Работа с конфигурационным файлом.
"""
import json
import os
from typing import List, Optional

from .tunnel import Tunnel
from .validators.config_validator import validate_config
from .validators.validation_errors import ValidationError


class Config:
    """Класс для работы с конфигурацией приложения."""

    def __init__(self, config_path: str = "~/.config/tynec/config.json"):
        path = config_path or "~/.config/tynec/config.json"
        self.config_path = os.path.abspath(os.path.expanduser(path))
        self.refresh_interval_seconds = 120
        self.tunnels: List[Tunnel] = []

    def load(self) -> bool:
        """Загрузка и проверка конфигурации из файла."""
        try:
            if not os.path.exists(self.config_path):
                return self._create_default_config()

            with open(self.config_path, "r", encoding="utf-8") as file:
                data = json.load(file)
        except (json.JSONDecodeError, OSError) as error:
            print(f"Ошибка загрузки конфигурации: {error}")
            return False

        try:
            validate_config(data)
            tunnels = [Tunnel.from_dict(item) for item in data["tunnels"]]
        except (ValidationError, KeyError, TypeError, ValueError) as error:
            print(f"Ошибка в конфигурации: {error}")
            return False

        self.refresh_interval_seconds = data["refresh_interval_seconds"]
        self.tunnels = tunnels
        return True

    def save(self) -> bool:
        """Сохранение конфигурации в файл."""
        data = {
            "refresh_interval_seconds": self.refresh_interval_seconds,
            "tunnels": [tunnel.to_dict() for tunnel in self.tunnels],
        }

        try:
            directory = os.path.dirname(self.config_path)
            if directory:
                os.makedirs(directory, exist_ok=True)

            with open(self.config_path, "w", encoding="utf-8") as file:
                json.dump(data, file, indent=2, ensure_ascii=False)
                file.write("\n")
            return True
        except OSError as error:
            print(f"Ошибка сохранения конфигурации: {error}")
            return False

    def _create_default_config(self) -> bool:
        """Создание конфигурационного файла по умолчанию."""
        self.refresh_interval_seconds = 120
        self.tunnels = []
        return self.save()

    def get_tunnel_by_name(self, name: str) -> Optional[Tunnel]:
        """Получение туннеля по имени."""
        for tunnel in self.tunnels:
            if tunnel.name == name:
                return tunnel
        return None

    def add_tunnel(self, tunnel: Tunnel) -> None:
        """Добавление нового туннеля в конфигурацию."""
        self.tunnels.append(tunnel)

    def remove_tunnel(self, name: str) -> bool:
        """Удаление туннеля по имени."""
        for index, tunnel in enumerate(self.tunnels):
            if tunnel.name == name:
                del self.tunnels[index]
                return True
        return False
