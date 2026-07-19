"""
Утилиты общего назначения.
"""
import os
import logging
from typing import Optional


def setup_logging(log_path: str = "~/.config/tynec/app.log") -> None:
    """
    Настройка логирования.
    
    Args:
        log_path: Путь к файлу лога
    """
    expanded_log_path = os.path.expanduser(log_path)
    os.makedirs(os.path.dirname(expanded_log_path), exist_ok=True)
    
    logging.basicConfig(
        filename=expanded_log_path,
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        encoding='utf-8'
    )


def get_logger(name: str) -> logging.Logger:
    """
    Получение логгера.
    
    Args:
        name: Имя логгера
        
    Returns:
        Logger объект
    """
    return logging.getLogger(name)


def create_lock_file(lock_path: str = "~/.config/tynec/.tynec.lock") -> bool:
    """
    Создание lock-файла для предотвращения многозапуска.
    
    Args:
        lock_path: Путь к lock-файлу
        
    Returns:
        True если файл успешно создан, False если уже существует
    """
    expanded_lock_path = os.path.expanduser(lock_path)
    os.makedirs(os.path.dirname(expanded_lock_path), exist_ok=True)
    
    try:
        # Пытаемся создать файл с exclusive access
        with open(expanded_lock_path, 'x') as f:
            f.write(str(os.getpid()))
        return True
    except FileExistsError:
        # Файл уже существует
        return False


def remove_lock_file(lock_path: str = "~/.config/tynec/.tynec.lock") -> None:
    """
    Удаление lock-файла.
    
    Args:
        lock_path: Путь к lock-файлу
    """
    expanded_lock_path = os.path.expanduser(lock_path)
    try:
        os.remove(expanded_lock_path)
    except OSError:
        pass  # Файл уже удален