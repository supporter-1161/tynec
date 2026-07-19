"""
Валидация конфигурации.
"""
import os
from typing import List
from .validation_errors import ConfigValidationError
from ..tunnel import Tunnel


def validate_config(config_data: dict) -> None:
    """
    Валидация всей конфигурации.
    
    Args:
        config_data: Данные конфигурации из JSON
        
    Raises:
        ConfigValidationError: При ошибках валидации
    """
    # Проверяем обязательные поля
    if "refresh_interval_seconds" not in config_data:
        raise ConfigValidationError("Поле 'refresh_interval_seconds' обязательно")
    
    if not isinstance(config_data["refresh_interval_seconds"], int):
        raise ConfigValidationError("Поле 'refresh_interval_seconds' должно быть целым числом")
    
    if "tunnels" not in config_data:
        raise ConfigValidationError("Поле 'tunnels' обязательно")
    
    if not isinstance(config_data["tunnels"], list):
        raise ConfigValidationError("Поле 'tunnels' должно быть массивом")
    
    # Валидация уникальности имен туннелей
    tunnel_names = [tunnel.get("name") for tunnel in config_data["tunnels"] if tunnel.get("name")]
    if len(tunnel_names) != len(set(tunnel_names)):
        raise ConfigValidationError("Имена туннелей должны быть уникальными")
    
    # Валидация каждого туннеля
    for i, tunnel_data in enumerate(config_data["tunnels"]):
        validate_tunnel(tunnel_data)


def validate_tunnel(tunnel_data: dict) -> None:
    """
    Валидация одного туннеля.
    
    Args:
        tunnel_data: Данные туннеля из JSON
        
    Raises:
        TunnelValidationError: При ошибках валидации
    """
    # Проверяем обязательные поля
    required_fields = ["name", "server", "local_port", "remote_host", "remote_port", "ssh_user"]
    for field in required_fields:
        if field not in tunnel_data:
            raise TunnelValidationError(f"Поле '{field}' обязательно для туннеля")
    
    # Проверяем имя
    if not isinstance(tunnel_data["name"], str) or not tunnel_data["name"].strip():
        raise TunnelValidationError("Поле 'name' должно быть непустой строкой")
    
    # Проверяем порты
    ports = ["local_port", "remote_port", "ssh_port"]
    for port_field in ports:
        if port_field in tunnel_data:
            port_value = tunnel_data[port_field]
            if not isinstance(port_value, int):
                raise TunnelValidationError(f"Поле '{port_field}' должно быть целым числом")
            if port_value < 1 or port_value > 65535:
                raise TunnelValidationError(f"Поле '{port_field}' должно быть в диапазоне 1-65535")
    
    # Проверяем существование файлов SSH ключей (если указаны)
    if "ssh_key" in tunnel_data and tunnel_data["ssh_key"]:
        ssh_key_path = tunnel_data["ssh_key"]
        if not isinstance(ssh_key_path, str):
            raise TunnelValidationError("Поле 'ssh_key' должно быть строкой")
        if not os.path.exists(os.path.expanduser(ssh_key_path)):
            raise TunnelValidationError(f"SSH ключ не найден: {ssh_key_path}")
    
    # Проверяем формат данных
    if not isinstance(tunnel_data["server"], str) or not tunnel_data["server"].strip():
        raise TunnelValidationError("Поле 'server' должно быть непустой строкой")
    
    if not isinstance(tunnel_data["remote_host"], str) or not tunnel_data["remote_host"].strip():
        raise TunnelValidationError("Поле 'remote_host' должно быть непустой строкой")
    
    if not isinstance(tunnel_data["ssh_user"], str) or not tunnel_data["ssh_user"].strip():
        raise TunnelValidationError("Поле 'ssh_user' должно быть непустой строкой")