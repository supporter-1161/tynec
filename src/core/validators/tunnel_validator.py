"""
Валидация туннелей.
"""
from .validation_errors import TunnelValidationError
from ..tunnel import Tunnel


def validate_tunnel_fields(tunnel: Tunnel) -> None:
    """
    Валидация полей туннеля.
    
    Args:
        tunnel: Объект туннеля
        
    Raises:
        TunnelValidationError: При ошибках валидации
    """
    # Проверяем обязательные поля
    if not tunnel.name or not tunnel.name.strip():
        raise TunnelValidationError("Поле 'name' должно быть непустой строкой")
    
    if not tunnel.server or not tunnel.server.strip():
        raise TunnelValidationError("Поле 'server' должно быть непустой строкой")
    
    if not tunnel.remote_host or not tunnel.remote_host.strip():
        raise TunnelValidationError("Поле 'remote_host' должно быть непустой строкой")
    
    if not tunnel.ssh_user or not tunnel.ssh_user.strip():
        raise TunnelValidationError("Поле 'ssh_user' должно быть непустой строкой")
    
    # Проверяем порты
    if tunnel.local_port < 1 or tunnel.local_port > 65535:
        raise TunnelValidationError("Поле 'local_port' должно быть в диапазоне 1-65535")
    
    if tunnel.remote_port < 1 or tunnel.remote_port > 65535:
        raise TunnelValidationError("Поле 'remote_port' должно быть в диапазоне 1-65535")
    
    if tunnel.ssh_port < 1 or tunnel.ssh_port > 65535:
        raise TunnelValidationError("Поле 'ssh_port' должно быть в диапазоне 1-65535")