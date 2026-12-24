#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"
export PYTHONPATH="${PWD}${PYTHONPATH:+:${PYTHONPATH}}"

python -m alembic -c alembic.ini upgrade head

if [[ "${SEED_DEMO_DATA:-false}" == "true" ]]; then
  python -m app.seed
fi

exec python -m uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
