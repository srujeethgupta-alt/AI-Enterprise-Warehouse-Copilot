#!/usr/bin/env bash
set -euo pipefail
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
"$PROJECT_ROOT/.venv/bin/python" -m uvicorn app.main:app --app-dir "$PROJECT_ROOT/backend" --host 0.0.0.0 --port 8001 --reload
