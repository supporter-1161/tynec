"""Валидация конфигурации Tynec."""

import os
import re
from typing import Any, Mapping

from .validation_errors import ConfigValidationError, TunnelValidationError


_REQUIRED_TUNNEL_FIELDS = (
    "name",
    "server",
    "local_port",
    "remote_host",
    "remote_port",
    "ssh_user",
)


def validate_config(config_data: Any) -> None:
    """Проверяет структуру и значения конфигурации."""
    if not isinstance(config_data, Mapping):
        raise ConfigValidationError("Конфигурация должна быть JSON-объектом")

    if "refresh_interval_seconds" not in config_data:
        raise ConfigValidationError("Поле 'refresh_interval_seconds' обязательно")

    refresh_interval = config_data["refresh_interval_seconds"]
    if (
        isinstance(refresh_interval, bool)
        or not isinstance(refresh_interval, int)
        or refresh_interval <= 0
    ):
        raise ConfigValidationError(
            "Поле 'refresh_interval_seconds' должно быть положительным целым числом"
        )

    if "tunnels" not in config_data:
        raise ConfigValidationError("Поле 'tunnels' обязательно")
    if not isinstance(config_data["tunnels"], list):
        raise ConfigValidationError("Поле 'tunnels' должно быть массивом")

    tunnel_names = set()
    for tunnel_data in config_data["tunnels"]:
        validate_tunnel(tunnel_data)
        name = tunnel_data["name"]
        if name in tunnel_names:
            raise ConfigValidationError("Имена туннелей должны быть уникальными")
        tunnel_names.add(name)


def validate_tunnel(tunnel_data: Any) -> None:
    """Проверяет описание одного туннеля."""
    if not isinstance(tunnel_data, Mapping):
        raise TunnelValidationError("Описание туннеля должно быть JSON-объектом")

    for field in _REQUIRED_TUNNEL_FIELDS:
        if field not in tunnel_data:
            raise TunnelValidationError(f"Поле '{field}' обязательно для туннеля")

    for field in ("name", "server", "remote_host", "ssh_user"):
        value = tunnel_data[field]
        if not isinstance(value, str) or not value.strip():
            raise TunnelValidationError(f"Поле '{field}' должно быть непустой строкой")

    for field in ("local_port", "remote_port", "ssh_port"):
        if field not in tunnel_data:
            continue
        value = tunnel_data[field]
        if isinstance(value, bool) or not isinstance(value, int):
            raise TunnelValidationError(f"Поле '{field}' должно быть целым числом")
        if not 1 <= value <= 65535:
            raise TunnelValidationError(
                f"Поле '{field}' должно быть в диапазоне 1-65535"
            )

    ssh_key = tunnel_data.get("ssh_key")
    if ssh_key:
        if not isinstance(ssh_key, str):
            raise TunnelValidationError("Поле 'ssh_key' должно быть строкой")
        if not os.path.isfile(os.path.expanduser(ssh_key)):
            raise TunnelValidationError(f"SSH ключ не найден: {ssh_key}")

    ssh_password = tunnel_data.get("ssh_password")
    if ssh_password is not None and not isinstance(ssh_password, str):
        raise TunnelValidationError("Поле 'ssh_password' должно быть строкой")

    validate_knock(tunnel_data.get("knock"))


def validate_knock(knock: Any) -> None:
    """Проверяет клиентскую конфигурацию TCP port knocking."""
    if knock is None:
        return
    if not isinstance(knock, Mapping):
        raise TunnelValidationError("Поле 'knock' должно быть JSON-объектом")

    host = knock.get("host")
    if not isinstance(host, str) or not host.strip():
        raise TunnelValidationError("Поле 'knock.host' должно быть непустой строкой")

    sequence = knock.get("sequence")
    if not isinstance(sequence, list) or not sequence:
        raise TunnelValidationError("Поле 'knock.sequence' должно быть непустым массивом")

    for index, hit in enumerate(sequence):
        if not isinstance(hit, str) or not re.fullmatch(r"[0-9]{1,5}:tcp", hit.lower()):
            raise TunnelValidationError(
                f"Элемент knock.sequence[{index}] должен иметь формат PORT:tcp"
            )
        port = int(hit.split(":", 1)[0])
        if not 1 <= port <= 65535:
            raise TunnelValidationError(
                f"Порт knock.sequence[{index}] должен быть в диапазоне 1-65535"
            )

    for field, default, minimum in (
        ("delay_ms", 300, 0),
        ("wait_after_ms", 1000, 0),
    ):
        value = knock.get(field, default)
        if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
            raise TunnelValidationError(
                f"Поле 'knock.{field}' должно быть целым числом не меньше {minimum}"
            )
