#!/usr/bin/env python3
"""
Точка входа в приложение Tynec.
"""
import sys
import os
import argparse
from pathlib import Path

# Добавляем src в путь Python
sys.path.insert(0, str(Path(__file__).parent))

from core.config import Config
from core.state import State
from core.ssh_handler import SSHHandler
from core.tunnel_manager import TunnelManager
from core.utils import setup_logging, create_lock_file, remove_lock_file
from app.application import TynecApp
from version import __version__


def main():
    """Основная функция приложения."""
    # Парсинг аргументов командной строки
    parser = argparse.ArgumentParser(description='SSH Tunnel Manager')
    parser.add_argument('--config', help='Путь к конфигурационному файлу')
    parser.add_argument('--version', action='version', version=f'Tynec {__version__}')
    args = parser.parse_args()
    
    # Настройка логирования
    setup_logging()
    
    # Проверка на многозапуск
    if not create_lock_file():
        print("Приложение уже запущено")
        return 1
    
    try:
        # Создание экземпляра приложения
        app = TynecApp(args.config)
        app.run()
    except KeyboardInterrupt:
        print("\nПрограмма прервана пользователем")
    except Exception as e:
        print(f"Ошибка приложения: {e}")
        return 1
    finally:
        # Удаление lock-файла при завершении
        remove_lock_file()
    
    return 0


if __name__ == "__main__":
    sys.exit(main())