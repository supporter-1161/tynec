"""Общие утилиты приложения."""

import logging
import os
from logging.handlers import RotatingFileHandler


TYNEC_LOGGER_NAME = "tynec"


def setup_logging(log_path: str = "~/.config/tynec/app.log") -> str:
    """Настроить явный rotating-файл логов и вернуть его путь."""
    expanded_log_path = os.path.abspath(os.path.expanduser(log_path))
    directory = os.path.dirname(expanded_log_path)
    if directory:
        os.makedirs(directory, exist_ok=True)

    logger = logging.getLogger(TYNEC_LOGGER_NAME)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    for handler in logger.handlers[:]:
        handler.close()
        logger.removeHandler(handler)

    handler = RotatingFileHandler(
        expanded_log_path,
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    handler.setFormatter(
        logging.Formatter(
            "%(asctime)s %(levelname)s %(name)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )
    logger.addHandler(handler)
    return expanded_log_path


def get_logger(name: str) -> logging.Logger:
    """Получить именованный логгер Tynec."""
    return logging.getLogger(f"{TYNEC_LOGGER_NAME}.{name}")


def _is_process_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except PermissionError:
        return True
    except OSError:
        return False


def create_lock_file(lock_path: str = "~/.config/tynec/.tynec.lock") -> bool:
    """Создать lock-файл, заменив lock от уже завершившегося процесса."""
    expanded_lock_path = os.path.abspath(os.path.expanduser(lock_path))
    directory = os.path.dirname(expanded_lock_path)
    if directory:
        os.makedirs(directory, exist_ok=True)

    for _ in range(2):
        try:
            with open(expanded_lock_path, "x", encoding="ascii") as file:
                file.write(str(os.getpid()))
            return True
        except FileExistsError:
            try:
                with open(expanded_lock_path, "r", encoding="ascii") as file:
                    pid = int(file.read().strip())
            except (OSError, ValueError):
                pid = None

            if pid is not None and _is_process_alive(pid):
                return False

            try:
                os.remove(expanded_lock_path)
            except FileNotFoundError:
                continue
            except OSError:
                return False

    return False


def remove_lock_file(lock_path: str = "~/.config/tynec/.tynec.lock") -> None:
    """Удалить lock-файл, если он существует."""
    expanded_lock_path = os.path.abspath(os.path.expanduser(lock_path))
    try:
        os.remove(expanded_lock_path)
    except OSError:
        pass
