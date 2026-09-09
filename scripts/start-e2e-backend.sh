#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$project_root"

e2e_db_path="${KSTOCK_E2E_DB_PATH:-/tmp/kstock-quant-e2e.db}"
case "$e2e_db_path" in
  /tmp/kstock-quant-e2e*.db) ;;
  *)
    echo "KSTOCK_E2E_DB_PATH must be an isolated /tmp/kstock-quant-e2e*.db path" >&2
    exit 1
    ;;
esac

if [ -x .venv/bin/python ]; then
  e2e_python=".venv/bin/python"
else
  e2e_python="python3"
fi

export DATABASE_URL="sqlite+pysqlite:///$e2e_db_path"
export DART_API_KEY="e2e-placeholder"
export JWT_SECRET_KEY="e2e-test-jwt-secret-key-not-for-production"
export AUTH_COOKIE_SECURE="false"
export FRONTEND_ORIGIN="http://127.0.0.1:13000"
export KSTOCK_E2E="1"

"$e2e_python" backend/e2e_fixture.py
exec "$e2e_python" -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 18001
