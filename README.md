# Switch

[![CI](https://github.com/jaehoshin123/switch-app/actions/workflows/ci.yml/badge.svg)](https://github.com/jaehoshin123/switch-app/actions/workflows/ci.yml)

아는 영어를 바로 말로 꺼내는 연습 앱. 한영 전환, 구동사, 이미지 전환 세 탭으로 되어 있다.

![한영 전환에서 내 답과 정답을 비교하는 화면](docs/typing-compare.jpg)

## 실행

Docker Desktop을 켠 뒤 실행한다.

```powershell
Copy-Item .env.example .env   # 처음 한 번. 열어서 POSTGRES_PASSWORD를 채운다(영문과 숫자만)
docker compose up -d --build --wait
```

http://localhost:3000 을 연다. API 문서는 http://localhost:8000/docs 에 있다. 모두 이 PC 안에서만 열린다.

- 멈추기: `docker compose down`. 학습 기록은 남는다. `-v`를 붙이면 기록까지 지워진다.
- DB 구조 맞추기와 예시 콘텐츠 넣기는 켤 때마다 `migrate`가 한다. 여러 번 해도 카드가 늘지 않는다.

## 구조

브라우저 → Next.js(`frontend`, `/api`를 넘겨줌) → FastAPI(`backend`) → PostgreSQL(`database`)

| 위치 | 내용 |
|---|---|
| `backend/app/scheduler.py` | 출제와 복습 간격 규칙 |
| `backend/app/study.py` | 문제 읽기, 힌트, 정답 확인, 평가, 필터 |
| `backend/app/library.py` | 구동사 학습, 즐겨찾기, 기록 초기화 |
| `backend/app/account.py` | 사용자 식별. 로그인을 붙일 자리 |
| `backend/app/models.py`, `backend/migrations` | DB 구조 |
| `backend/seeds` | 예시 문장 30, 구동사 의미 12, 활용 시험 14, 이미지 4 |
| `frontend/src/data` | API 호출, 이 브라우저에서 보던 위치와 입력 중인 내용 |
| `frontend/src/components` | 화면 |

정답은 확인 버튼을 누른 뒤에만 서버가 보낸다.

## 개발

화면을 고칠 때는 프런트만 따로 켜면 바로 반영된다.

```powershell
docker compose stop frontend
cd frontend
npm install
npm run dev
```

| 검사 | 명령 |
|---|---|
| 프런트 | `frontend`에서 `npm test`, `npm run typecheck`, `npm run build` |
| 백엔드 | `docker compose up -d --wait database` 후 `backend`에서 `uv run pytest`, `uv run ruff check .` |
| DB 구조 변경 | `DATABASE_URL`을 지정하고 `backend`에서 `uv run alembic revision --autogenerate -m "설명"` |

백엔드 테스트는 `switch_test`라는 별도 DB를 만들어 쓰고 지운다. push하면 GitHub Actions가 같은 검사와 Docker 전체 실행을 돌린다.

키보드: 스페이스바(입력 중에는 Enter) 정답 확인, 1·2·3 못함·애매함·잘함, 구동사 학습에서 좌우 방향키 이동

## 임시로 정한 것

- 로그인 없음. 모든 요청을 사용자 한 명으로 본다. 로그인을 붙이기 전에는 인터넷에 공개하지 않는다.
- 신규 문제: 자가 평가를 한 번도 하지 않은 문제. 문제를 보기만 한 것은 신규로 남는다.
- 복습 간격: 못함 10분, 애매함 4시간, 잘함 1일 → 3일 → 7일 → 14일
- 하루 목표 기본값: 한영 1,000 / 활용 시험 200 / 이미지 100. 같은 문제는 하루에 한 번만 센다. 하루는 한국 시간 기준이다.
- 콘텐츠는 모두 사람 검수 전이다(`review_status = sample`). 구동사 빈도는 확인하지 않아 순위를 비워 두었다.
- 이미지 4장은 개발용으로 직접 그린 그림이다.

## 아직 없는 것

로그인, 콘텐츠 대량 적재 작업(data-worker), 비슷한 문장 검사(임베딩), 서버 배포, iOS/Android 앱
