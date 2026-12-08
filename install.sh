#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="${PYTHON:-python3}"
DATA_DIR="${TYNEC_DATA_DIR:-${XDG_DATA_HOME:-$HOME/.local/share}/tynec}"
BIN_DIR="${TYNEC_BIN_DIR:-$HOME/.local/bin}"
VENV_DIR="$DATA_DIR/venv"

fail() {
    printf 'tynec installer: %s\n' "$*" >&2
    exit 1
}

command -v "$PYTHON_BIN" >/dev/null 2>&1 || fail "не найден $PYTHON_BIN"
command -v ssh >/dev/null 2>&1 || fail "не найден ssh; установите OpenSSH client через пакетный менеджер ОС"

"$PYTHON_BIN" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else 1)' \
    || fail "нужен Python 3.9 или новее"

mkdir -p "$DATA_DIR" "$BIN_DIR"

if [ -x "$VENV_DIR/bin/python" ]; then
    "$VENV_DIR/bin/python" -m venv --upgrade "$VENV_DIR"
else
    "$PYTHON_BIN" -m venv "$VENV_DIR" \
        || fail "не удалось создать venv; на Debian/Ubuntu установите пакет python3-venv"
fi

"$VENV_DIR/bin/python" -m pip install --disable-pip-version-check --upgrade "$PROJECT_ROOT"
ln -sfn "$VENV_DIR/bin/tynec" "$BIN_DIR/tynec"

printf 'Tynec установлен.\n'
printf 'Команда: %s\n' "$BIN_DIR/tynec"
printf 'Проверьте: %s --version\n' "$BIN_DIR/tynec"
if [[ ":${PATH}:" != *":$BIN_DIR:"* ]]; then
    printf 'Добавьте %s в PATH, если команда tynec не находится автоматически.\n' "$BIN_DIR"
fi
if ! command -v knock >/dev/null 2>&1; then
    printf 'Предупреждение: knock не найден; он нужен только для туннелей с блоком knock.\n' >&2
fi
