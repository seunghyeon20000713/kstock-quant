# K-Stock Quant

**국내주식 팩터 기반 퀀트 스크리너**입니다. OpenDART·KRX 데이터를 바탕으로 KOSPI 종목의 재무·가치·모멘텀 지표를 비교하고, 웹에서 랭킹과 관심 종목을 탐색합니다.

> 이 프로젝트는 데이터 해석을 돕는 도구이며, 투자 추천이나 매수·매도 지시가 아닙니다. 투자 판단과 책임은 사용자에게 있습니다.

## 핵심 기능

- OpenDART 재무·공시와 KRX 시세 수집
- ROE, PER, PBR, 6개월 모멘텀 기반 상대 점수·랭킹
- `UNIVERSE_SIZE`로 제어하는 KOSPI 분석 유니버스(최대 100개)
- 재무 데이터 미충족 종목 자동 제외 및 시가총액 후보 보충
- 전 종목 성공 후에만 발행하는 원자적 ranking snapshot, 실패 시 이전 성공 랭킹 유지
- 종목 상세, 랭킹 이력, 저장된 최근 공시
- 회원가입, HttpOnly cookie JWT 인증, 이메일 인증·비밀번호 재설정 개발용 outbox
- DB 관심 종목, 개인 전략 가중치, 알림 기준 설정·알림 센터
- 검색·등급·위험 신호 필터, 개인화 정렬, CSV 다운로드
- Worker heartbeat, readiness/health 상태, Alembic migration, DB backup/restore, CI·Playwright E2E

## 화면 미리보기

### 대시보드

![검색·등급·위험 신호·랭킹 변동 필터와 저장 조건, CSV 다운로드가 있는 K-Stock Quant 대시보드](https://github.com/seunghyeon20000713/kstock-quant/raw/refs/heads/main/docs/screenshots/dashboard.png)

검색·등급·위험 신호·랭킹 변동 필터를 조합해 스크리너 결과를 탐색하고, 로그인 사용자는 현재 조건을 저장해 다시 적용할 수 있습니다. 조건에 맞는 전체 결과는 CSV로 다운로드할 수 있습니다.

### 2종목 비교

![SK하이닉스와 SK스퀘어의 순위, 점수, 팩터 점수와 재무 지표를 나란히 비교하는 화면](https://github.com/seunghyeon20000713/kstock-quant/raw/refs/heads/main/docs/screenshots/compare.png)

현재 분석 유니버스 안에서 두 종목의 핵심 팩터 점수와 재무 지표를 나란히 비교하는 상대 분석 화면입니다.

### 종목 상세

![SK하이닉스의 점수 해석, 랭킹 변화 추이, 최근 공시와 실제 재무 지표를 보여 주는 종목 상세 화면](https://github.com/seunghyeon20000713/kstock-quant/raw/refs/heads/main/docs/screenshots/stock-detail.png)

종목별 점수 해석, 랭킹 변화 추이, 저장된 최근 공시, ROE·PER·PBR·6개월 모멘텀 등 실제 지표를 함께 확인할 수 있습니다.

## 시스템 구조

```mermaid
flowchart LR
  User[Browser] --> FE[Next.js Frontend]
  FE --> API[FastAPI Backend]
  API --> DB[(PostgreSQL)]
  Worker[Docker Worker] --> DB
  Worker --> DART[OpenDART]
  Worker --> KRX[KRX]
  CI[GitHub Actions] --> Tests[pytest · lint · Playwright]
```

## 기술 스택

| 구분 | 구성 |
| --- | --- |
| Frontend | Next.js, React, TypeScript, Tailwind CSS |
| Backend | FastAPI, SQLAlchemy, Pydantic, PyJWT, pwdlib/Argon2 |
| DB | PostgreSQL, SQLite(E2E fixture) |
| Infra | Docker Compose, Nginx(운영 구성), Alembic |
| Test / CI | pytest, Playwright, ESLint, GitHub Actions |

## 빠른 시작

1. `.env.example`을 참고해 개인용 `.env`를 만듭니다. 실제 키·비밀번호·JWT secret은 Git에 저장하지 않습니다.
2. API, Worker, PostgreSQL을 실행합니다.

```bash
docker compose --env-file .env -f infrastructure/docker-compose.yml up --build
```

3. 별도 터미널에서 frontend를 실행합니다.

```bash
cd frontend
npm install
npm run dev
```

- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8001`

Docker Desktop과 WSL 조합에서 credential helper 문제가 있으면 다음처럼 Docker config를 지정할 수 있습니다.

```bash
docker --config /home/ubuntu/.docker-no-creds compose --env-file .env -f infrastructure/docker-compose.yml up --build
```

## 테스트와 품질 확인

```bash
.venv/bin/pytest -q backend
cd frontend && npm run lint
cd frontend && npm run test:e2e
git diff --check
```

현재 확인된 기준은 backend **56 passed**, frontend lint 성공, E2E **2회 연속 1 passed**입니다. GitHub Actions는 pytest, frontend lint, Playwright E2E와 실패 artifact 업로드를 실행합니다.

## 데이터 신뢰성·운영 설계

- 지표 수집은 전체 대상이 성공한 뒤 하나의 transaction으로 저장하고 snapshot을 발행합니다. 실패 실행은 기존 성공 랭킹을 덮어쓰지 않습니다.
- metric/disclosure run 기록과 Worker heartbeat를 DB에 남기고, data-status와 readiness endpoint에서 상태를 표시합니다.
- 공시는 OpenDART pagination·cursor·접수번호 중복 방지로 수집하며, 조회 API는 저장된 DB 데이터만 읽습니다.
- Alembic safe bootstrap은 빈 DB와 기존 호환 DB를 구분합니다. 기존 구조가 baseline과 다르면 자동 stamp하지 않고 중단합니다.
- `scripts/backup-db.sh`, `scripts/restore-db.sh`는 PostgreSQL custom dump 백업과 확인된 복구 절차를 제공합니다.

## 프로젝트 범위와 한계

- 실제 거래 주문, 실시간 체결, 실제 이메일 발송, 외부 운영 배포는 범위 밖입니다.
- 개발용 이메일 outbox는 개발·E2E 검증을 위한 구조이며 외부 발송 서비스가 아닙니다.
- 데이터 소스의 제공 범위·지연·누락에 따라 결과가 달라질 수 있으며, 투자 수익이나 정확성을 보장하지 않습니다.

## 디렉터리 구조

```text
.
├── backend/                 # FastAPI, 수집 Worker, 모델, Alembic, pytest
├── frontend/                # Next.js 화면과 Playwright E2E
├── infrastructure/          # development/production Docker Compose, Nginx
├── scripts/                 # E2E backend, PostgreSQL backup/restore 도구
├── .github/workflows/       # GitHub Actions CI
└── .env.example             # 공개 가능한 환경변수 템플릿
```
