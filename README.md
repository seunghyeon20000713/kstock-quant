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

## 운영 배포 전 체크리스트

- `infrastructure/docker-compose.prod.yml`을 사용합니다. 이 구성은 PostgreSQL·backend 포트를 호스트에 공개하지 않고 Nginx만 HTTP 포트를 엽니다.
- 공개 HTTPS 도메인을 `FRONTEND_ORIGIN`, `NGINX_SERVER_NAME`에 설정하고, `NEXT_PUBLIC_API_BASE_URL`은 빈 값으로 두어 브라우저 요청이 같은 출처의 `/api/` 프록시를 사용하게 합니다.
- HTTPS 종료를 Nginx 또는 신뢰할 수 있는 로드밸런서에 구성하고 `AUTH_COOKIE_SECURE=true`로 설정합니다. 인증서와 모든 비밀값은 Git 밖의 secret 관리 수단으로 제공합니다.
- 운영 서버에서 이미지 빌드, DB 백업·복구 절차, healthcheck, 로그 및 수집 실패 경고를 점검한 뒤 배포합니다.
