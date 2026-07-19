#!/usr/bin/env python3
"""
Простой скрипт для тестирования работы приложения.
"""
import sys
import os

# Добавляем src в путь Python
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from core.config import Config
from core.state import State
from core.tunnel import Tunnel
from core.tunnel_manager import TunnelManager
from core.ssh_handler import SSHHandler
from core.utils import setup_logging

def test_imports():
    """Тестирование импортов."""
    print("✓ Все модули успешно импортированы")
    
def test_tunnel():
    """Тестирование класса туннеля."""
    tunnel = Tunnel(
        name="test_tunnel",
        server="test-server",
        local_port=8080,
        remote_host="127.0.0.1",
        remote_port=80,
        ssh_user="testuser"
    )
    
    # Проверяем создание
    assert tunnel.name == "test_tunnel"
    assert tunnel.server == "test-server"
    assert tunnel.local_port == 8080
    assert tunnel.remote_host == "127.0.0.1"
    assert tunnel.remote_port == 80
    assert tunnel.ssh_user == "testuser"
    
    # Проверяем методы
    data = tunnel.to_dict()
    new_tunnel = Tunnel.from_dict(data)
    
    assert new_tunnel.name == "test_tunnel"
    assert new_tunnel.is_alive() == False  # Не запущен
    
    print("✓ Класс туннеля работает корректно")
    
def test_config():
    """Тестирование работы с конфигурацией."""
    config = Config()
    print("✓ Конфигурационный класс создан")
    
def test_state():
    """Тестирование работы со статусом."""
    state = State()
    print("✓ Класс состояния создан")

def main():
    """Основная функция тестирования."""
    print("=== Тестирование проекта Tynec ===")
    
    try:
        test_imports()
        test_tunnel()
        test_config()
        test_state()
        
        print("\n✓ Все тесты пройдены успешно!")
        return 0
        
    except Exception as e:
        print(f"\n✗ Ошибка при тестировании: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())