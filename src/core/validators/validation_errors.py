"""
Классы исключений валидации.
"""


class ValidationError(Exception):
    """Базовое исключение валидации."""
    pass


class ConfigValidationError(ValidationError):
    """Исключение для ошибок валидации конфигурации."""
    pass


class TunnelValidationError(ValidationError):
    """Исключение для ошибок валидации туннеля."""
    pass