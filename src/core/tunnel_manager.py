"""
Управление туннелями: координация работы всех туннелей, восстановление, обнаружение процессов.
"""
import os
import time
import psutil
from typing import List, Tuple
from .tunnel import Tunnel
from .config import Config
from .state import State
from .ssh_handler import SSHHandler


class TunnelManager:
    """Класс для управления туннелями."""
    
    def __init__(self, config: Config, state: State, ssh_handler: SSHHandler):
        self.config = config
        self.state = state
        self.ssh_handler = ssh_handler
        
    def load_and_initialize(self) -> bool:
        """Загрузка конфигурации и состояния, обнаружение "левых" процессов."""
        # Загружаем конфигурацию
        if not self.config.load():
            return False
            
        # Загружаем состояние
        if not self.state.load():
            return False
            
        # Обнаруживаем "левые" процессы
        self._detect_orphaned_processes()
        
        # Восстанавливаем туннели
        self._restore_tunnels()
        
        return True
    
    def _detect_orphaned_processes(self) -> None:
        """Обнаружение "левых" процессов туннелей."""
        # Для каждого туннеля из состояния проверяем, существует ли он в конфиге
        for state_tunnel in self.state.tunnels[:]:  # Создаем копию списка для итерации
            if not self.config.get_tunnel_by_name(state_tunnel.name):
                # Туннель из состояния не найден в конфиге - это "левый" процесс
                # Проверяем, жив ли он
                if state_tunnel.is_alive():
                    # Процесс все еще жив - нужно принять решение
                    print(f"Обнаружен \"левый\" процесс туннеля {state_tunnel.name}")
                    # В реальной реализации здесь будет диалог с пользователем
                    # Для тестирования просто помечаем как orphaned
                    state_tunnel.status = "orphaned"
                else:
                    # Процесс мертв - удаляем из состояния
                    self.state.tunnels.remove(state_tunnel)
    
    def _restore_tunnels(self) -> None:
        """Восстановление туннелей."""
        for state_tunnel in self.state.tunnels:
            if state_tunnel.status == "running":
                # Проверяем, жив ли процесс
                if not state_tunnel.is_alive():
                    # Процесс мертв - обновляем статус
                    state_tunnel.status = "stopped"
                    state_tunnel.pid = None
                    state_tunnel.start_time = None
    
    def start_tunnel(self, tunnel_name: str) -> Tuple[bool, str]:
        """Запуск туннеля по имени."""
        tunnel = self.config.get_tunnel_by_name(tunnel_name)
        if not tunnel:
            return False, f"Туннель {tunnel_name} не найден"
            
        # Проверяем, не запущен ли он уже
        if tunnel.status == "running":
            return False, f"Туннель {tunnel_name} уже запущен"
            
        # Запускаем туннель через SSH handler
        success, message = self.ssh_handler.start_tunnel(tunnel)
        
        if success:
            # Обновляем состояние
            self.state.add_or_update_tunnel(tunnel)
            self.state.save()
            
        return success, message
    
    def stop_tunnel(self, tunnel_name: str) -> Tuple[bool, str]:
        """Остановка туннеля по имени."""
        tunnel = self.config.get_tunnel_by_name(tunnel_name)
        if not tunnel:
            return False, f"Туннель {tunnel_name} не найден"
            
        # Проверяем, запущен ли он
        if tunnel.status != "running":
            return False, f"Туннель {tunnel_name} не запущен"
            
        # Останавливаем туннель через SSH handler
        success, message = self.ssh_handler.stop_tunnel(tunnel)
        
        if success:
            # Обновляем состояние
            self.state.add_or_update_tunnel(tunnel)
            self.state.save()
            
        return success, message
    
    def refresh_all_tunnels(self) -> None:
        """Обновление статусов всех туннелей."""
        for tunnel in self.config.tunnels:
            if tunnel.status == "running":
                # Проверяем, жив ли процесс
                if not tunnel.is_alive():
                    # Процесс мертв - обновляем статус
                    tunnel.status = "stopped"
                    tunnel.pid = None
                    tunnel.start_time = None
                else:
                    # Обновляем время работы
                    pass  # Время работы будет обновлено при отображении
        
        # Сохраняем состояние
        for tunnel in self.config.tunnels:
            self.state.add_or_update_tunnel(tunnel)
        self.state.save()
    
    def get_all_tunnels(self) -> List[Tunnel]:
        """Получение всех туннелей."""
        return self.config.tunnels
    
    def update_tunnel_status(self, tunnel_name: str) -> None:
        """Обновление статуса конкретного туннеля."""
        tunnel = self.config.get_tunnel_by_name(tunnel_name)
        if not tunnel:
            return
            
        if tunnel.status == "running":
            # Проверяем, жив ли процесс
            if not tunnel.is_alive():
                # Процесс мертв - обновляем статус
                tunnel.status = "stopped"
                tunnel.pid = None
                tunnel.start_time = None
        else:
            # Для остановленных туннелей проверяем, может быть они снова запущены
            pass
    
    def cleanup(self) -> None:
        """Очистка всех процессов при завершении."""
        self.ssh_handler.cleanup()