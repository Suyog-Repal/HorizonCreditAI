#!/usr/bin/env bash
set -euo pipefail

export PYTHONPATH="${PYTHONPATH:+${PYTHONPATH}:}backend"

python -m alembic -c backend/alembic.ini upgrade head

if [[ "${SEED_DEMO_DATA:-false}" == "true" ]]; then
  python -m app.seed
fi

exec python -m uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
