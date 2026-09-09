# K-Stock Quant

국내주식 데이터를 바탕으로 퀀트 분석, 종목 랭킹, 백테스트, 관심종목 관리를 제공하는 웹 서비스입니다.

## 데이터 소스

- OpenDART: 재무제표와 공시
- 증권사 API: 실시간 시세와 계좌 정보

## 개발 상태

서비스 기반 구조를 만드는 중입니다.

## 로컬 실행

1. `.env.example`을 참고해 로컬 전용 `.env`를 만들고 필요한 값을 설정합니다. `.env`는 Git에 올리지 않습니다.
2. API·Worker·PostgreSQL은 `docker compose --env-file .env -f infrastructure/docker-compose.yml up --build`로 실행합니다. 이 개발용 Compose는 PostgreSQL과 API 포트를 로컬에서 열어 둡니다.
3. 프론트 개발 서버는 `cd frontend && npm run dev`로 별도 실행합니다. 로컬에서는 `FRONTEND_ORIGIN`을 프론트 주소로, `NEXT_PUBLIC_API_BASE_URL`을 API 주소로 설정하고 `AUTH_COOKIE_SECURE`은 HTTPS 여부에 맞춥니다.

## E2E 브라우저 테스트

`cd frontend && npm run test:e2e`를 실행하면 Playwright가 전용 SQLite fixture와 테스트 전용 환경변수로 backend·frontend를 시작합니다. 실제 OpenDART·KRX, 로컬 `.env`, 개발 DB는 사용하지 않습니다. 최초 한 번은 `npx playwright install chromium`으로 테스트 브라우저를 설치합니다.

## PostgreSQL 백업·복구

백업과 복구는 실행 중인 Docker PostgreSQL 컨테이너 내부의 `pg_dump`·`pg_restore`를 사용합니다. 비밀번호는 명령줄에 전달하거나 출력하지 않습니다.

1. 로컬 Compose를 실행한 뒤 백업합니다.

   ```bash
   bash scripts/backup-db.sh
   ```

   `backups/kstock_quant_YYYYMMDD_HHMMSS_KST.dump` 형식의 압축 custom dump가 생성됩니다. `ls -lh backups/`로 파일 크기와 생성 시각을 확인합니다. `backups/`는 Git에서 제외됩니다.

2. 운영 Compose를 사용할 때는 같은 명령에 Compose 파일을 명시합니다.

   ```bash
   KSTOCK_COMPOSE_FILE=infrastructure/docker-compose.prod.yml bash scripts/backup-db.sh
   ```

   Compose가 아닌 이름으로 컨테이너를 관리한다면 `KSTOCK_DB_CONTAINER=<실행중인_DB_컨테이너>`를 명시할 수 있습니다. 이 값에는 비밀번호를 넣지 않습니다.

3. 복구는 기존 DB 객체와 데이터를 삭제·덮어쓸 수 있습니다. 먼저 새 백업을 만들고 대상 환경·파일명을 재확인한 뒤에만 실행합니다.

   ```bash
   bash scripts/restore-db.sh backups/kstock_quant_YYYYMMDD_HHMMSS_KST.dump --confirm-restore
   ```

   `--confirm-restore` 없이 실행하면 복구하지 않습니다. 복구 후에는 backend·worker healthcheck와 주요 랭킹·로그인 데이터를 확인하세요.

## 운영 배포 전 체크리스트

- `infrastructure/docker-compose.prod.yml`을 사용합니다. 이 구성은 PostgreSQL·backend 포트를 호스트에 공개하지 않고 Nginx만 HTTP 포트를 엽니다.
- 공개 HTTPS 도메인을 `FRONTEND_ORIGIN`, `NGINX_SERVER_NAME`에 설정하고, `NEXT_PUBLIC_API_BASE_URL`은 빈 값으로 두어 브라우저 요청이 같은 출처의 `/api/` 프록시를 사용하게 합니다.
- HTTPS 종료를 Nginx 또는 신뢰할 수 있는 로드밸런서에 구성하고 `AUTH_COOKIE_SECURE=true`로 설정합니다. 인증서와 모든 비밀값은 Git 밖의 secret 관리 수단으로 제공합니다.
- 운영 서버에서 이미지 빌드, DB 백업·복구 절차, healthcheck, 로그 및 수집 실패 경고를 점검한 뒤 배포합니다.
