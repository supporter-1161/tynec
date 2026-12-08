#!/usr/bin/env bash
set -euo pipefail

DATA_DIR="${TYNEC_DATA_DIR:-${XDG_DATA_HOME:-$HOME/.local/share}/tynec}"
BIN_DIR="${TYNEC_BIN_DIR:-$HOME/.local/bin}"

rm -f "$BIN_DIR/tynec"
rm -rf "$DATA_DIR"

printf 'Tynec удалён. Конфигурация и состояние в ~/.config/tynec не тронуты.\n'
