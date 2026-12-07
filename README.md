# Tynec - SSH Tunnel Manager

Tynec (произносится "тунец") - консольное TUI-приложение для управления SSH-туннелями под ОС Linux.

## Особенности

- Управление SSH-туннелями: запуск, остановка, мониторинг статуса
- Восстановление после сбоев
- TUI интерфейс с помощью библиотеки Textual
- Поддержка конфигурационных файлов и состояния
- Обнаружение "левых" процессов туннелей
- Автоматическое обновление статусов

## Установка

1. Создайте виртуальное окружение:
```bash
python3 -m venv venv
source venv/bin/activate
```

2. Установите зависимости:
```bash
pip install -r requirements.txt
```

## Использование

Запуск приложения:
```bash
python src/main.py
```

Для указания другого пути к конфигурационному файлу:
```bash
python src/main.py --config /path/to/config.json
```

Проверка проекта:
```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

## Конфигурация

Конфигурационный файл по умолчанию: `~/.config/tynec/config.json`

Пример конфигурации:
```json
{
  "refresh_interval_seconds": 120,
  "tunnels": [
    {
      "name": "magma_web",
      "server": "vps178",
      "local_port": 14652,
      "remote_host": "127.0.0.1",
      "remote_port": 14652,
      "ssh_user": "user123",
      "ssh_key": "/home/user/.ssh/id_rsa",
      "ssh_port": 22
    }
  ]
}
```

## Структура проекта

```
tynec/
├── src/
│   ├── __init__.py
│   ├── main.py                 # Точка входа
│   ├── app/                    # TUI интерфейс
│   │   ├── __init__.py
│   │   ├── application.py      # Главный класс TUI приложения
│   │   └── screens/            # Разделение UI на экраны/виджеты
│   │       ├── __init__.py
│   │       ├── main_screen.py
│   │       └── modal_dialogs.py
│   ├── core/                   # Бизнес-логика
│   │   ├── __init__.py
│   │   ├── tunnel_manager.py   # Управление туннелями
│   │   ├── tunnel.py           # Класс туннеля
│   │   ├── config.py           # Работа с конфигурацией
│   │   ├── state.py            # Работа с состоянием
│   │   ├── ssh_handler.py      # Обертка для SSH операций
│   │   ├── utils.py            # Утилиты
│   │   └── validators/         # Валидация и проверки
│   │       ├── __init__.py
│   │       ├── tunnel_validator.py  # Валидация туннелей
│   │       ├── config_validator.py  # Валидация конфигурации
│   │       ├── port_checker.py      # Проверка занятости портов
│   │       ├── file_validator.py    # Проверка файлов (ключи и т.д.)
│   │       ├── ssh_validator.py     # Проверка доступности SSH сервера
│   │       └── validation_errors.py # Классы исключений валидации
│   ├── services/               # Сервисы/плагины (будущее пока заглушка)
│   │   ├── __init__.py
│   │   ├── plugin_loader.py    # Загрузчик плагинов
│   │   └── base_service.py     # Базовый класс сервиса
│   └── cli/                    # CLI инструменты
│       ├── __init__.py
│       └── commands.py
├── requirements.txt
└── README.md
```

## Управление

- `↑/↓` — навигация по туннелям
- `Пробел` — запуск/остановка выбранного туннеля
- `F3` — остановить все работающие туннели
- `F5` — ручное обновление статусов всех туннелей
- `Ctrl+C` / `q` — выход с сохранением туннелей
- `Ctrl+Q` — выход с остановкой всех туннелей
- В нижней панели отображается журнал событий и ошибок

## Требования

- Python 3.9+
- `textual` (TUI)
- `psutil` (работа с процессами)

## Безопасность

- Рекомендуется SSH-ключ или ssh-agent; приложение не передаёт `ssh_password` в `ssh`
- SSH запускается без `-f`, чтобы приложение могло контролировать реальный PID
- Проверка host key использует `StrictHostKeyChecking=accept-new`
- Конфигурация и состояние хранятся в JSON; ограничьте права каталога `~/.config/tynec`
- Защита от многозапуска через lock-файл с восстановлением после stale lock