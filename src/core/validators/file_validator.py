"""
Проверка файлов (SSH ключи и т.д.).
"""
import os
from typing import Optional
from .validation_errors import TunnelValidationError


def validate_ssh_key_file(key_path: Optional[str]) -> None:
    """
    Проверяет существование SSH ключа.
    
    Args:
        key_path: Путь к SSH ключу
        
    Raises:
        TunnelValidationError: Если файл не существует или недоступен
    """
    if key_path is None or not key_path.strip():
        return  # Необязательное поле
        
    expanded_path = os.path.expanduser(key_path)
    if not os.path.exists(expanded_path):
        raise TunnelValidationError(f"SSH ключ не найден: {key_path}")
        
    if not os.path.isfile(expanded_path):
        raise TunnelValidationError(f"Путь не является файлом: {key_path}")
        
    # Проверяем, что файл доступен для чтения
    try:
        with open(expanded_path, 'r') as f:
            f.read(1)  # Простая проверка доступности
    except IOError:
        raise TunnelValidationError(f"SSH ключ недоступен для чтения: {key_path}")