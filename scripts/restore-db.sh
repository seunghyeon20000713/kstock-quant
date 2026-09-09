#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
compose_file="${KSTOCK_COMPOSE_FILE:-$project_root/infrastructure/docker-compose.yml}"
if [[ "$compose_file" != /* ]]; then
  compose_file="$project_root/$compose_file"
fi

usage() {
  echo "사용법: bash scripts/restore-db.sh backups/파일.dump --confirm-restore" >&2
}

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

if [[ $# -ne 2 || "$2" != "--confirm-restore" ]]; then
  usage
  echo "경고: 복구는 기존 PostgreSQL 데이터를 덮어쓸 수 있으므로 --confirm-restore가 반드시 필요합니다." >&2
  exit 1
fi

backup_file="$1"
if [[ "$backup_file" != *.dump ]]; then
  echo "복구 파일은 backup-db.sh가 만든 .dump 파일이어야 합니다." >&2
  exit 1
fi
if [[ ! -f "$backup_file" || ! -r "$backup_file" ]]; then
  echo "읽을 수 있는 백업 파일을 찾지 못했습니다: $backup_file" >&2
  exit 1
fi

container="$(resolve_db_container)"
echo "경고: 다음 복구는 기존 DB 객체와 데이터를 삭제·덮어쓸 수 있습니다."
echo "복구 파일: $backup_file"
echo "대상 컨테이너: $container"

docker exec -i "$container" sh -c 'exec pg_restore --clean --if-exists --no-owner --no-privileges -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < "$backup_file"
echo "복구 완료. backend와 worker 상태 및 데이터 정합성을 확인하세요."
