#!/usr/bin/env bash
# Run a SQL file against the Docker MySQL instance (from repo root).
# Usage: ./scripts/run_sql.sh sql/examples/01_monthly_revenue.sql

set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SQL_FILE="${1:?Usage: $0 path/to/file.sql}"
if [[ "$SQL_FILE" = /* ]]; then
  FULL="$SQL_FILE"
else
  FULL="$ROOT/$SQL_FILE"
fi
exec docker compose -f "$ROOT/docker-compose.yml" exec -T db \
  mysql -uroot -pretailpass retail_dw < "$FULL"
