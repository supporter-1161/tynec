"""
Класс туннеля для управления SSH-соединением.
"""
import time
import psutil
from typing import Optional, Dict, Any


class Tunnel:
    """Класс, представляющий один SSH туннель."""
    
    def __init__(self, name: str, server: str, local_port: int, remote_host: str, 
                 remote_port: int, ssh_user: str, ssh_key: Optional[str] = None,
                 ssh_password: Optional[str] = None, ssh_port: int = 22):
        self.name = name
        self.server = server
        self.local_port = local_port
        self.remote_host = remote_host
        self.remote_port = remote_port
        self.ssh_user = ssh_user
        self.ssh_key = ssh_key
        self.ssh_password = ssh_password
        self.ssh_port = ssh_port
        self.knock: Optional[Dict[str, Any]] = None
        
        # Статусы туннеля
        self.status = "stopped"  # stopped, running, error, orphaned
        self.pid: Optional[int] = None
        self.start_time: Optional[float] = None
        self.last_error: Optional[str] = None
        self.last_used: Optional[float] = None
        
    def to_dict(self) -> Dict[str, Any]:
        """Преобразование туннеля в словарь для сохранения в JSON."""
        return {
            "name": self.name,
            "server": self.server,
            "local_port": self.local_port,
            "remote_host": self.remote_host,
            "remote_port": self.remote_port,
            "ssh_user": self.ssh_user,
            "ssh_key": self.ssh_key,
            "ssh_password": self.ssh_password,
            "ssh_port": self.ssh_port,
            "knock": self.knock,
            "status": self.status,
            "pid": self.pid,
            "start_time": self.start_time,
            "last_error": self.last_error,
            "last_used": self.last_used
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Tunnel':
        """Создание туннеля из словаря."""
        tunnel = cls(
            name=data["name"],
            server=data["server"],
            local_port=data["local_port"],
            remote_host=data["remote_host"],
            remote_port=data["remote_port"],
            ssh_user=data["ssh_user"],
            ssh_key=data.get("ssh_key"),
            ssh_password=data.get("ssh_password"),
            ssh_port=data.get("ssh_port", 22)
        )
        tunnel.knock = data.get("knock")
        
        # Восстановление дополнительных полей
        tunnel.status = data.get("status", "stopped")
        tunnel.pid = data.get("pid")
        tunnel.start_time = data.get("start_time")
        tunnel.last_error = data.get("last_error")
        tunnel.last_used = data.get("last_used")
        
        return tunnel
    
    def is_alive(self) -> bool:
        """Проверяет, жив ли процесс туннеля."""
        if self.pid is None:
            return False
            
        try:
            process = psutil.Process(self.pid)
            return process.is_running() and process.status() != psutil.STATUS_ZOMBIE
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return False
    
    def get_uptime(self) -> str:
        """Возвращает время работы туннеля в формате HH:MM:SS."""
        if self.start_time is None:
            return "--"
            
        uptime_seconds = int(time.time() - self.start_time)
        hours = uptime_seconds // 3600
        minutes = (uptime_seconds % 3600) // 60
        seconds = uptime_seconds % 60
        
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    
    def get_last_used(self) -> str:
        """Возвращает дату последнего использования в формате d.m.Y H:M."""
        if self.last_used is None:
            return "Never"
            
        return time.strftime("%d.%m.%y %H:%M", time.localtime(self.last_used))
    
    def __str__(self) -> str:
        """Строковое представление туннеля."""
        return f"Tunnel(name='{self.name}', server='{self.server}', status='{self.status}')"