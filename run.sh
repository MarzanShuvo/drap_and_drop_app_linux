#!/usr/bin/env bash
set -euo pipefail

# Prevent system/ROS Qt libraries from overriding PySide6 bundled Qt.
unset LD_LIBRARY_PATH

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
exec "$SCRIPT_DIR/.venv/bin/python" "$SCRIPT_DIR/main.py"
