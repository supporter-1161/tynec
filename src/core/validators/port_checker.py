"""
Проверка занятости портов.
"""
import socket
from typing import List


def is_port_free(port: int) -> bool:
    """
    Проверяет, свободен ли порт.
    
    Args:
        port: Номер порта
        
    Returns:
        bool: True если порт свободен
    """
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(('localhost', port))
            s.listen(1)
            return True
    except OSError:
        return False


def check_ports_free(ports: List[int]) -> List[bool]:
    """
    Проверяет, свободны ли указанные порты.
    
    Args:
        ports: Список номеров портов
        
    Returns:
        Список соответствий (True если порт свободен)
    """
    return [is_port_free(port) for port in ports]