# Switch

[![web](https://github.com/jaehoshin123/switch-app/actions/workflows/web.yml/badge.svg)](https://github.com/jaehoshin123/switch-app/actions/workflows/web.yml)
[![backend](https://github.com/jaehoshin123/switch-app/actions/workflows/backend.yml/badge.svg)](https://github.com/jaehoshin123/switch-app/actions/workflows/backend.yml)
[![compose](https://github.com/jaehoshin123/switch-app/actions/workflows/compose.yml/badge.svg)](https://github.com/jaehoshin123/switch-app/actions/workflows/compose.yml)
[![android](https://github.com/jaehoshin123/switch-app/actions/workflows/android.yml/badge.svg)](https://github.com/jaehoshin123/switch-app/actions/workflows/android.yml)

아는 영어를 바로 말로 꺼내는 연습 앱. 영단어, 문장 한영 전환, 구동사, 이미지 전환, 마이페이지 다섯 탭으로 되어 있다.

![영단어 문제와 정답 비교 화면](docs/screens.png)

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

브라우저 → Next.js(`apps/web`, `/api`를 넘겨줌) → FastAPI(`services/backend`) → PostgreSQL(`database`)

안드로이드 앱(`apps/mobile`, Flutter) → FastAPI. 웹과 같은 API를 쓴다.

한 저장소에 모아 두고, 빌드와 검사는 앱마다 따로 돌린다. 화면 앱은 `apps/`, 서버는 `services/`에 둔다.

| 위치 | 내용 |
|---|---|
| `services/backend/app/scheduler.py` | 출제와 복습 간격 규칙 |
| `services/backend/app/study.py` | 문제 읽기, 힌트, 정답 확인, 평가, 필터 |
| `services/backend/app/library.py` | 구동사 학습, 즐겨찾기, 기록 초기화 |
| `apps/web/src/components/Auth.tsx` | 로그인(`/login`), 회원가입(`/signup`) 화면 |
| `services/backend/app/account.py` | 가입, 로그인, 사용자 식별 |
| `services/backend/app/models.py`, `services/backend/migrations` | DB 구조 |
| `services/backend/seeds` | 예시 단어 40, 문장 30, 구동사 의미 12, 활용 시험 14, 이미지 4 |
| `services/backend/media` | 이미지 문제의 그림. `/api/media`로 내보낸다 |
| `apps/web/src/data` | API 호출, 이 브라우저에서 보던 위치와 입력 중인 내용 |
| `apps/web/src/components` | 화면 |
| `apps/mobile` | 안드로이드 앱. 자세한 위치는 [여기](apps/mobile/README.md)에 있다 |

정답은 확인 버튼을 누른 뒤에만 서버가 보낸다.

## 개발

화면을 고칠 때는 웹만 따로 켜면 바로 반영된다.

```powershell
docker compose stop web
cd apps/web
npm install
npm run dev
```

### 안드로이드 앱

Flutter 3.50, JDK 21, Android SDK 36이 필요하다. 서버를 켠 상태에서 에뮬레이터를 띄우거나 USB 디버깅을 켠 휴대폰을 연결한 뒤 실행한다.

```powershell
adb reverse tcp:8000 tcp:8000   # 기기의 8000번 포트를 이 PC의 서버에 잇는다. 다시 연결하면 또 해야 한다
cd apps/mobile
flutter run
```

서버를 외부에 열지 않아도 된다. 다른 서버를 쓰려면 `--dart-define=API_URL=https://주소`를 붙인다. http 접속은 개발용 빌드에서만 된다.

| 검사 | 명령 |
|---|---|
| 웹 | `apps/web`에서 `npm test`, `npm run typecheck`, `npm run build` |
| 안드로이드 | `apps/mobile`에서 `flutter analyze`, `flutter test`, `flutter build apk --debug` |
| 백엔드 | `docker compose up -d --wait database` 후 `services/backend`에서 `uv run pytest`, `uv run ruff check .` |
| DB 구조 변경 | `DATABASE_URL`을 지정하고 `services/backend`에서 `uv run alembic revision --autogenerate -m "설명"` |

백엔드 테스트는 `switch_test`라는 별도 DB를 만들어 쓰고 지운다. push하면 GitHub Actions가 바뀐 쪽만 검사한다(`web.yml`, `backend.yml`, `android.yml`). 웹이나 백엔드가 바뀌면 Docker 전체 실행도 확인한다(`compose.yml`).

키보드: 스페이스바(입력 중에는 Enter) 정답 확인, 1·2·3 못함·애매함·잘함, 구동사 학습에서 좌우 방향키 이동

## 임시로 정한 것

- 로그인하지 않아도 학습할 수 있다. 기록은 브라우저별로 저장되고, 가입하면 그 기록이 계정에 이어진다. 기존 계정으로 로그인하면 계정의 기록으로 바뀐다.
- 비밀번호는 argon2id 해시로 저장한다. 비밀번호 찾기, 이메일 확인, 로그인 시도 횟수 제한은 없다. 인터넷에 공개하려면 먼저 이것들을 넣고 `COOKIE_SECURE=true`와 https를 쓴다.
- 구동사는 등록된 순서대로 4개씩 묶는다. "다음"으로 넘기면 학습한 것으로 기록하고, 묶음의 마지막 것을 펼치면 활용 시험(`/phrasal-verbs/exam`) 버튼이 나타난다. 시험은 학습 화면 위를 덮는 화면으로 열리고, 지금까지 학습한 구동사에서만 나온다. 나갔다가 다시 열면 풀던 문제부터 이어진다.
- 활용 시험은 목표 구동사를 학습했을 때만, 학습한 구동사를 정답과 섞어 4개까지 힌트로 보여 준다. 이 목록은 힌트 사용으로 세지 않는다.
- 신규 문제: 자가 평가를 한 번도 하지 않은 문제. 문제를 보기만 한 것은 신규로 남는다.
- 복습 간격: 못함 10분, 애매함 4시간, 잘함 1일 → 3일 → 7일 → 14일
- 하루 목표 기본값: 영단어 100 / 문장 한영 1,000 / 이미지 100. 같은 문제는 하루에 한 번만 센다. 하루는 한국 시간 기준이다.
- 콘텐츠는 모두 사람 검수 전이다(`review_status = sample`). 구동사 빈도는 확인하지 않아 순위를 비워 두었다.
- 이미지 4장은 개발용으로 직접 그린 그림이다.

## 아직 없는 것

비밀번호 찾기와 변경, 콘텐츠 대량 적재 작업(data-worker), 비슷한 문장 검사(임베딩), 서버 배포, iOS 앱, 안드로이드 앱의 구동사 검색과 스토어 배포용 서명
