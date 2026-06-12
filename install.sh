#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
BIN_DIR="${HOME}/.local/bin"

python3 -m venv "${ROOT}/.venv"
"${ROOT}/.venv/bin/pip" install -e "${ROOT}" -q

mkdir -p "${BIN_DIR}"
ln -sf "${ROOT}/.venv/bin/jockey" "${BIN_DIR}/jockey"

echo "Installed: ${BIN_DIR}/jockey"
"${BIN_DIR}/jockey" --version
