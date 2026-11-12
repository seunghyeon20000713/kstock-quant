# K-Stock Quant — 팩터 스크리너 → AI 퀀트 리서치 플랫폼으로 확장 중

## 현재 상태 (2026-11-12 백업에서 복원)
- 2026년 9월에 만든 **국내주식 팩터 기반 퀀트 스크리너**. 자세한 기능은 README.md 참고.
- OpenDART·KRX 데이터 → KOSPI 상위 최대 100종목 → ROE·PER·PBR·6개월 모멘텀 백분위 점수 → 랭킹
- 회원가입(JWT 쿠키), 관심 종목, 개인 전략 가중치, 알림, 공시, Worker, Alembic, Docker, CI, Playwright E2E 포함
- GitHub 원격 저장소는 삭제된 상태. 로컬 git 기록(45커밋)은 남아 있음 → 새 레포 만들어 push 예정

## 이번 목표
AI/퀀트 직무 **취업 포트폴리오**로 만들기. 기존 웹 서비스 위에 아래를 추가한다.
1. **백테스트**: 팩터 점수 상위 종목 전략이 KOSPI보다 나았는지 검증
2. **ML 신호**: 팩터 + 가격 피처로 수익률 방향 예측, walk-forward 검증
3. **LangGraph 에이전트**: 랭킹·백테스트·ML·공시(DART, 이미 DB에 있음)를 툴로 쓰는 리서치 에이전트
4. (선택) 미국 주식 확장

## 개발자(나)에 대해 — 중요
- 이 코드는 내가 개발을 잘 모를 때 지시만 해서 만든 거라 **구조와 동작을 거의 이해하지 못한 상태**다.
- 그래서 지금은 **이해 → 정리 → 확장** 순서로 간다. 기능을 서둘러 추가하지 말고, 내가 설명할 수 있게 만드는 게 우선.
- 국비과정에서 Python, pandas, 크롤링, 통계, 시계열(ARIMA), scikit-learn, 신경망 기초를 배웠다.
  FastAPI, SQLAlchemy, React/Next.js, Docker, LangGraph는 잘 모른다.
- 코드를 설명하거나 바꿀 때 **한국어로, 비유를 섞어 쉽게** 설명해줘. 새 개념은 한두 줄로 짚어줘.
- 큰 변경 전에는 계획을 먼저 보여주고 내 확인을 받아줘.
- 면접 대비용으로 설계 결정은 `docs/decisions.md`에, 이해한 내용은 `docs/understanding.md`에 남긴다.
- 개발 환경: Windows + WSL(Ubuntu) + VS Code.

## 구조 (현재)
```
backend/        FastAPI 앱(main.py), 수집 Worker(jobs/), 모델(models.py), Alembic, tests/
                ※ 파일 40여 개가 한 폴더에 평평하게 있음 → 2단계에서 api/services/repositories로 정리 예정
frontend/       Next.js 16(App Router) + React 19 + TypeScript + Tailwind 4, Playwright E2E
infrastructure/ docker-compose(개발/운영), nginx
scripts/        DB 백업·복구, E2E용 백엔드 실행
main.py         (루트) 초기에 만든 테스트용 파일로 보임 — 정리 대상
```

## 실행 명령어
```bash
# 전체(API + Worker + PostgreSQL)
docker compose --env-file .env -f infrastructure/docker-compose.yml up --build
# 백엔드 테스트
python -m venv .venv && .venv/bin/pip install -r backend/requirements.txt -r backend/requirements-dev.txt
.venv/bin/pytest -q backend
# 프론트엔드
cd frontend && npm install && npm run dev   # http://localhost:3000, API는 :8001
npm run lint
npm run test:e2e
```

## 개발 규칙
- `.env`(실제 API 키 포함)는 절대 커밋하지 않는다. `.env.example`만 커밋.
- 기존 테스트(backend 62개, E2E)는 항상 통과 상태를 유지한다. 리팩터링 전후로 테스트 실행.
- **미래 정보 누출 금지**: 백테스트·ML에서 t 시점 판단은 t 시점까지 공개된 데이터로만.
  재무 데이터는 공시일 기준으로 사용하고, 학습/검증은 시간 순서 분할 또는 walk-forward.
- 백테스트에 수수료·세금·슬리피지 반영. 생존 편향(현재 상장 종목만 쓰는 문제)은 한계로 명시.
- 실제 주문 기능은 만들지 않는다 (필요하면 모의투자만).
- 커밋은 작게, 메시지는 `feat:`, `fix:`, `refactor:`, `docs:`, `test:` 형식.

## 진행 상황
`docs/ROADMAP.md` 참고.
