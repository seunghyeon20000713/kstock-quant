#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
backup_dir="$project_root/backups"
compose_file="${KSTOCK_COMPOSE_FILE:-$project_root/infrastructure/docker-compose.yml}"
if [[ "$compose_file" != /* ]]; then
  compose_file="$project_root/$compose_file"
fi

resolve_db_container() {
  if [[ -n "${KSTOCK_DB_CONTAINER:-}" ]]; then
    printf '%s\n' "$KSTOCK_DB_CONTAINER"
    return
  fi

  if [[ ! -f "$compose_file" ]]; then
    echo "Compose 파일을 찾을 수 없습니다: $compose_file" >&2
    exit 1
  fi

  local compose_args=(-f "$compose_file")
  if [[ -n "${KSTOCK_COMPOSE_PROJECT:-}" ]]; then
    compose_args+=(-p "$KSTOCK_COMPOSE_PROJECT")
  fi

  local container
  container="$(docker compose "${compose_args[@]}" ps -q db)"
  if [[ -z "$container" ]]; then
    echo "실행 중인 db 컨테이너를 찾지 못했습니다. KSTOCK_DB_CONTAINER를 지정하거나 Compose를 먼저 시작하세요." >&2
    exit 1
  fi
  printf '%s\n' "$container"
}

umask 077
mkdir -p "$backup_dir"
timestamp="$(TZ=Asia/Seoul date +%Y%m%d_%H%M%S_KST)"
backup_file="$backup_dir/kstock_quant_${timestamp}.dump"
if [[ -e "$backup_file" ]]; then
  echo "같은 이름의 백업 파일이 이미 있습니다: $backup_file" >&2
  exit 1
fi
temporary_file="$(mktemp "$backup_dir/.kstock_quant_${timestamp}.XXXXXX.tmp")"
container="$(resolve_db_container)"

cleanup() {
  if [[ -n "${temporary_file:-}" ]]; then
    rm -f "$temporary_file"
  fi
}
trap cleanup EXIT INT TERM

echo "PostgreSQL 백업을 시작합니다: $backup_file"
if ! docker exec "$container" sh -c 'exec pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' > "$temporary_file"; then
  echo "백업에 실패했습니다. 완성된 백업 파일은 만들지 않았습니다." >&2
  exit 1
fi

mv "$temporary_file" "$backup_file"
temporary_file=""
trap - EXIT INT TERM
echo "백업 완료: $backup_file"
