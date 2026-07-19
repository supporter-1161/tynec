"""
Обертка для SSH операций.
"""
import subprocess
import shlex
import signal
import time
import os
from typing import Optional, Tuple
from .tunnel import Tunnel


class SSHHandler:
    """Класс для работы с SSH-процессами."""
    
    def __init__(self):
        self.running_processes = {}  # Словарь: tunnel_name -> process_id
    
    def start_tunnel(self, tunnel: Tunnel) -> Tuple[bool, str]:
        """
        Запуск SSH туннеля.
        
        Returns:
            Tuple[bool, str]: (успешно, сообщение)
        """
        try:
            # Проверяем, не запущен ли уже такой туннель
            if tunnel.name in self.running_processes:
                return False, f"Туннель {tunnel.name} уже запущен"
            
            # Формируем команду SSH
            cmd = ["ssh"]
            
            # Добавляем порт SSH если указан
            if tunnel.ssh_port != 22:
                cmd.extend(["-p", str(tunnel.ssh_port)])
            
            # Добавляем ключ аутентификации если указан
            if tunnel.ssh_key:
                cmd.extend(["-i", tunnel.ssh_key])
            
            # Отключаем проверку хоста (для простоты)
            cmd.extend(["-o", "StrictHostKeyChecking=no"])
            
            # Включаем режим туннелирования
            cmd.extend([
                "-L", f"{tunnel.local_port}:{tunnel.remote_host}:{tunnel.remote_port}",
                "-N",  # Не выполняем команды на удаленной машине
                "-f",  # Запускаем в фоне
                "-o", "ExitOnForwardFailure=yes"
            ])
            
            # Добавляем пользователя и сервер
            cmd.append(f"{tunnel.ssh_user}@{tunnel.server}")
            
            # Выполняем команду
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Ждем немного чтобы проверить статус запуска
            time.sleep(1)
            
            if process.poll() is not None:
                # Процесс завершился сразу - ошибка
                stdout, stderr = process.communicate()
                return False, f"Ошибка запуска туннеля: {stderr.strip() or stdout.strip()}"
            
            # Сохраняем PID процесса
            tunnel.pid = process.pid
            tunnel.start_time = time.time()
            tunnel.status = "running"
            tunnel.last_used = time.time()
            
            self.running_processes[tunnel.name] = process.pid
            
            return True, f"Туннель {tunnel.name} успешно запущен (PID: {process.pid})"
            
        except Exception as e:
            return False, f"Ошибка при запуске туннеля: {str(e)}"
    
    def stop_tunnel(self, tunnel: Tunnel) -> Tuple[bool, str]:
        """
        Остановка SSH туннеля.
        
        Returns:
            Tuple[bool, str]: (успешно, сообщение)
        """
        try:
            if tunnel.name not in self.running_processes:
                return False, f"Туннель {tunnel.name} не запущен"
            
            pid = self.running_processes[tunnel.name]
            
            # Пытаемся завершить процесс
            try:
                os.kill(pid, signal.SIGTERM)
                # Ждем немного для graceful shutdown
                time.sleep(1)
                
                # Проверяем, жив ли процесс
                if self._is_process_alive(pid):
                    # Если все еще жив - посылаем SIGKILL
                    os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                # Процесс уже завершен
                pass
            
            # Удаляем из списка запущенных процессов
            del self.running_processes[tunnel.name]
            
            # Обновляем состояние туннеля
            tunnel.status = "stopped"
            tunnel.pid = None
            tunnel.start_time = None
            
            return True, f"Туннель {tunnel.name} успешно остановлен"
            
        except Exception as e:
            return False, f"Ошибка при остановке туннеля: {str(e)}"
    
    def _is_process_alive(self, pid: int) -> bool:
        """Проверяет, жив ли процесс по PID."""
        try:
            os.kill(pid, 0)  # Не отправляем сигнал, просто проверяем существование
            return True
        except OSError:
            return False
    
    def is_tunnel_running(self, tunnel: Tunnel) -> bool:
        """
        Проверяет, запущен ли туннель.
        
        Returns:
            bool: True если туннель запущен
        """
        if tunnel.name not in self.running_processes:
            return False
            
        pid = self.running_processes[tunnel.name]
        return self._is_process_alive(pid)
    
    def cleanup(self) -> None:
        """Очистка всех процессов."""
        for name, pid in list(self.running_processes.items()):
            try:
                os.kill(pid, signal.SIGTERM)
                time.sleep(0.1)
                if self._is_process_alive(pid):
                    os.kill(pid, signal.SIGKILL)
            except (ProcessLookupError, OSError):
                pass
        
        self.running_processes.clear()