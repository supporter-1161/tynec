"""Работа с файлом состояния туннелей."""

import json
import os
from typing import List, Optional

from .tunnel import Tunnel


class State:
    """Хранит runtime-состояние туннелей между запусками."""

    def __init__(self, state_path: str = "~/.config/tynec/state.json"):
        path = state_path or "~/.config/tynec/state.json"
        self.state_path = os.path.abspath(os.path.expanduser(path))
        self.tunnels: List[Tunnel] = []

    def load(self) -> bool:
        """Загрузить состояние, не меняя его при ошибке."""
        try:
            if not os.path.exists(self.state_path):
                return self._create_empty_state()

            with open(self.state_path, "r", encoding="utf-8") as file:
                data = json.load(file)
            if not isinstance(data, dict):
                raise ValueError("корень state должен быть JSON-объектом")

            loaded_tunnels = [Tunnel.from_dict(item) for item in data.get("tunnels", [])]
        except (json.JSONDecodeError, OSError, TypeError, KeyError, ValueError) as error:
            print(f"Ошибка загрузки состояния: {error}")
            return False

        self.tunnels = loaded_tunnels
        return True

    def save(self) -> bool:
        """Сохранить состояние в файл."""
        data = {"tunnels": [tunnel.to_dict() for tunnel in self.tunnels]}
        try:
            directory = os.path.dirname(self.state_path)
            if directory:
                os.makedirs(directory, exist_ok=True)

            with open(self.state_path, "w", encoding="utf-8") as file:
                json.dump(data, file, indent=2, ensure_ascii=False)
                file.write("\n")
            return True
        except OSError as error:
            print(f"Ошибка сохранения состояния: {error}")
            return False

    def _create_empty_state(self) -> bool:
        """Создать пустой state-файл."""
        self.tunnels = []
        return self.save()

    def get_tunnel_by_name(self, name: str) -> Optional[Tunnel]:
        """Получить туннель по имени."""
        for tunnel in self.tunnels:
            if tunnel.name == name:
                return tunnel
        return None

    def add_or_update_tunnel(self, tunnel: Tunnel) -> None:
        """Добавить туннель или заменить состояние существующего."""
        for index, existing_tunnel in enumerate(self.tunnels):
            if existing_tunnel.name == tunnel.name:
                self.tunnels[index] = tunnel
                return
        self.tunnels.append(tunnel)

    def remove_tunnel(self, name: str) -> bool:
        """Удалить туннель по имени."""
        for index, tunnel in enumerate(self.tunnels):
            if tunnel.name == name:
                del self.tunnels[index]
                return True
        return False

    def clear(self) -> None:
        """Очистить состояние."""
        self.tunnels = []
