#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

python scripts/check_build_config.py
python -m unittest discover -s tests -v
python -m compileall -q main.py tv_protocol.py tests scripts
ruff check .
ruff format --check .
