"""
Работа с файлом состояния.
"""
import json
import os
from typing import List, Dict, Any, Optional
from .tunnel import Tunnel


class State:
    """Класс для работы с состоянием туннелей."""
    
    def __init__(self, state_path: str = "~/.config/tynec/state.json"):
        self.state_path = os.path.expanduser(state_path)
        self.tunnels: List[Tunnel] = []
        
    def load(self) -> bool:
        """Загрузка состояния из файла."""
        try:
            if not os.path.exists(self.state_path):
                # Если файл не существует, создаем его пустым
                self._create_empty_state()
                return True
                
            with open(self.state_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            self.tunnels = []
            tunnels_data = data.get("tunnels", [])
            for tunnel_data in tunnels_data:
                tunnel = Tunnel.from_dict(tunnel_data)
                self.tunnels.append(tunnel)
                
            return True
            
        except (json.JSONDecodeError, IOError) as e:
            print(f"Ошибка загрузки состояния: {e}")
            return False
    
    def save(self) -> bool:
        """Сохранение состояния в файл."""
        try:
            # Подготовка данных для сохранения
            data = {
                "tunnels": [tunnel.to_dict() for tunnel in self.tunnels]
            }
            
            # Создание директории, если она не существует
            os.makedirs(os.path.dirname(self.state_path), exist_ok=True)
            
            with open(self.state_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                
            return True
            
        except IOError as e:
            print(f"Ошибка сохранения состояния: {e}")
            return False
    
    def _create_empty_state(self) -> None:
        """Создание пустого файла состояния."""
        self.tunnels = []
        self.save()
    
    def get_tunnel_by_name(self, name: str) -> Optional[Tunnel]:
        """Получение туннеля по имени."""
        for tunnel in self.tunnels:
            if tunnel.name == name:
                return tunnel
        return None
    
    def add_or_update_tunnel(self, tunnel: Tunnel) -> None:
        """Добавление нового туннеля или обновление существующего."""
        # Проверяем, существует ли уже такой туннель
        for i, existing_tunnel in enumerate(self.tunnels):
            if existing_tunnel.name == tunnel.name:
                # Обновляем существующий
                self.tunnels[i] = tunnel
                return
                
        # Добавляем новый
        self.tunnels.append(tunnel)
    
    def remove_tunnel(self, name: str) -> bool:
        """Удаление туннеля по имени."""
        for i, tunnel in enumerate(self.tunnels):
            if tunnel.name == name:
                del self.tunnels[i]
                return True
        return False
    
    def clear(self) -> None:
        """Очистка состояния."""
        self.tunnels = []