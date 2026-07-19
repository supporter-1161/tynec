"""
Работа с конфигурационным файлом.
"""
import json
import os
from typing import List, Dict, Any, Optional
from .tunnel import Tunnel


class Config:
    """Класс для работы с конфигурацией приложения."""
    
    def __init__(self, config_path: str = "~/.config/tynec/config.json"):
        self.config_path = os.path.expanduser(config_path)
        self.refresh_interval_seconds = 120
        self.tunnels: List[Tunnel] = []
        
    def load(self) -> bool:
        """Загрузка конфигурации из файла."""
        try:
            if not os.path.exists(self.config_path):
                # Если файл не существует, создаем его по умолчанию
                self._create_default_config()
                return True
                
            with open(self.config_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            self.refresh_interval_seconds = data.get("refresh_interval_seconds", 120)
            self.tunnels = []
            
            tunnels_data = data.get("tunnels", [])
            for tunnel_data in tunnels_data:
                tunnel = Tunnel.from_dict(tunnel_data)
                self.tunnels.append(tunnel)
                
            return True
            
        except (json.JSONDecodeError, IOError) as e:
            print(f"Ошибка загрузки конфигурации: {e}")
            return False
    
    def save(self) -> bool:
        """Сохранение конфигурации в файл."""
        try:
            # Подготовка данных для сохранения
            data = {
                "refresh_interval_seconds": self.refresh_interval_seconds,
                "tunnels": [tunnel.to_dict() for tunnel in self.tunnels]
            }
            
            # Создание директории, если она не существует
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
            
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                
            return True
            
        except IOError as e:
            print(f"Ошибка сохранения конфигурации: {e}")
            return False
    
    def _create_default_config(self) -> None:
        """Создание конфигурационного файла по умолчанию."""
        # Создаем пустую конфигурацию
        self.tunnels = []
        self.save()
    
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
        for i, tunnel in enumerate(self.tunnels):
            if tunnel.name == name:
                del self.tunnels[i]
                return True
        return False