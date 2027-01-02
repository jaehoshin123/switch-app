# Switch

[![web](https://github.com/jaehoshin123/switch-app/actions/workflows/web.yml/badge.svg)](https://github.com/jaehoshin123/switch-app/actions/workflows/web.yml)
[![backend](https://github.com/jaehoshin123/switch-app/actions/workflows/backend.yml/badge.svg)](https://github.com/jaehoshin123/switch-app/actions/workflows/backend.yml)
[![compose](https://github.com/jaehoshin123/switch-app/actions/workflows/compose.yml/badge.svg)](https://github.com/jaehoshin123/switch-app/actions/workflows/compose.yml)
[![android](https://github.com/jaehoshin123/switch-app/actions/workflows/android.yml/badge.svg)](https://github.com/jaehoshin123/switch-app/actions/workflows/android.yml)

아는 영어를 바로 꺼내 쓰는 연습 앱. 한국어나 그림을 보고 영어로 쓰면 AI가 맞고 틀림과 고칠 점을 알려 준다.

**써 보기: https://switch-app-pink.vercel.app** (가입해야 학습할 수 있다)

| 탭 | 하는 일 | 하루 새 문제 |
|---|---|---|
| 영단어 | 한국어 뜻을 보고 영단어 쓰기 | 50 |
| 문장 한영 전환 | 한국어 문장을 영어로 쓰기 | 7 |
| 홈 | 오늘의 학습, 학습 달력, 탭마다 오늘 정답률과 오답 다시 보기 | |
| 구동사 | 구동사 카드로 배우고, 원할 때 시험 창을 열어 영작하기 | 10 |
| 이미지 전환 | 그림을 영어로 설명하기 | 5 |

- 웹은 Vercel과 Neon의 무료 요금제로 배포되어 있다. 안드로이드 앱은 아직 PC의 서버에 연결하는 개발용 버전이고, 스토어에는 없다. iOS 앱은 아직 없다.
- 틀린 문제는 다음 날, 맞힌 문제는 간격을 늘려 가며 다시 나온다. 못 한 새 문제는 다음 날로 넘어간다.

| 부분 | 기술 |
|---|---|
| 웹 | Next.js, TypeScript |
| 안드로이드 | Flutter |
| 백엔드 | FastAPI, SQLAlchemy, Alembic |
| DB | PostgreSQL (PC에서는 Docker, 배포는 Neon) |
| AI 채점 | Gemini Flash-Lite 무료 등급. 문제마다 한 번만 부르고 정해진 JSON으로 받는다 |

## PC에서 실행

Docker Desktop을 켠 뒤 실행한다.

```powershell
Copy-Item .env.example .env   # 처음 한 번. 열어서 POSTGRES_PASSWORD를 채운다(영문과 숫자만)
docker compose up -d --build --wait
```

http://localhost:3000 을 연다. 배포된 앱과 DB가 달라서 계정과 기록도 따로다. API 문서는 http://localhost:8000/docs 에 있다. 모두 이 PC 안에서만 열린다.

비밀번호 찾기 인증번호는 진짜 이메일로 가지 않고 개발용 메일함 http://localhost:8025 에 모인다. 진짜로 보내려면 `.env`에 `SMTP_HOST`, `SMTP_PORT`(587), `SMTP_USER`, `SMTP_PASSWORD`, `MAIL_FROM`을 채우고 다시 켠다.

### AI 채점 켜기

[Google AI Studio](https://aistudio.google.com/apikey)에서 무료 API 키를 만들어 `.env`의 `GEMINI_API_KEY=` 뒤에 붙여 넣고 `docker compose up -d --wait`를 다시 실행한다. 키는 코드나 채팅에 적지 않는다. 키가 없어도 앱은 돌아가지만 정답과 다르게 쓴 문장은 채점하지 못한다.

기본 모델은 `gemini-3.5-flash-lite`이고, 무료 한도를 다 썼거나 붐비면 `gemini-3.1-flash-lite`에 묻는다. 무료 등급에서는 보낸 문제와 답을 Google이 제품 개선에 쓰고 사람이 읽을 수도 있으니 답에 개인정보를 쓰지 않는다. 만 18세 이상만 쓸 수 있고, 유럽 사용자에게 공개하려면 유료 등급이어야 한다(2027-01-02 확인).

OpenAI와 같은 형식의 다른 서버는 `LLM_BASE_URL`, `LLM_MODELS`, `LLM_API_KEY`로 바꿔 쓴다.

### 멈추기와 DB

- 멈추기: `docker compose down`. 학습 기록은 남고, `docker compose up -d --wait`로 다시 켠다. 배포된 앱에는 영향이 없다. `-v`를 붙이면 기록까지 지워진다.
- DB 구조 맞추기와 예시 콘텐츠 넣기는 켤 때마다 `migrate`가 한다. 여러 번 해도 카드가 늘지 않는다.

## 인터넷에 배포하기

[Vercel](https://vercel.com/new) 무료 요금제(개인, 비상업용만)에 웹과 백엔드를 함께 올리고, DB는 Neon 무료 요금제를 쓴다. 설정은 `vercel.json`에 있다. 지금 배포된 앱도 이렇게 올렸다. `main`에 push하면 자동으로 다시 배포된다.

1. Vercel에서 이 저장소를 Import한다. Root Directory는 그대로 두고, 환경 변수 `GEMINI_API_KEY`를 넣고 Deploy를 누른다. 아직 DB가 없어 로그인은 되지 않는다.
2. 프로젝트의 Storage에서 Neon을 만들고 연결한다. 요금제는 Free. 지역은 `vercel.json`의 `regions`와 같아야 한다(지금은 미국 동부 `iad1`). 문제 하나를 넘길 때 DB에 26번쯤 물어서, 지역이 다르면 몇 초씩 걸린다.
3. Deployments에서 Redeploy한다. 배포할 때마다 `services/backend/build.py`가 DB 구조를 맞추고 콘텐츠를 넣는다.

환경 변수를 바꿨을 때도 다시 배포해야 적용된다. `/api/health`를 열면 서버와 DB가 살아 있는지, AI 키가 들어갔는지(`"ai": "on"`) 볼 수 있다.

비밀번호 찾기 메일은 `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `MAIL_FROM`을 환경 변수로 넣어야 나간다. 넣기 전에는 메일을 보낼 수 없다고 알려 준다.

## 구조

브라우저 → Next.js(`apps/web`) → FastAPI(`services/backend`) → PostgreSQL. `/api` 요청은 PC에서는 Next.js가, 배포한 곳에서는 Vercel이 백엔드로 넘긴다.

안드로이드 앱(`apps/mobile`, Flutter) → FastAPI. 웹과 같은 API를 쓴다.

한 저장소에 모아 두고, 빌드와 검사는 앱마다 따로 돌린다. 화면 앱은 `apps/`, 서버는 `services/`에 둔다.

| 위치 | 내용 |
|---|---|
| `services/backend/app/scheduler.py` | 출제와 복습 간격 규칙 |
| `services/backend/app/study.py` | 문제 읽기, 힌트, 정답 확인, 이전/다음, 필터 |
| `services/backend/app/grader.py` | 답 채점. AI 호출은 `ask_ai` 함수 하나에만 있다. 주소와 모델은 `.env`에서 바꾼다 |
| `services/backend/app/limits.py` | 로그인, 가입, AI 호출 횟수 제한 |
| `services/backend/app/deploy.py`, `services/backend/build.py`, `vercel.json` | 인터넷에 배포할 때 쓰는 시작 파일, 준비 작업, 설정 |
| `services/backend/app/plans.py` | 하루 학습량과 못 한 양 넘기기 |
| `services/backend/app/home.py`, `results.py` | 홈 화면의 오늘 현황과 달력, 탭마다 정답률과 오답 |
| `services/backend/app/phrasal_study.py` | 구동사 카드와 시험에서 다음에 낼 것 고르기 |
| `services/backend/app/library.py` | 구동사 학습, 즐겨찾기, 기록 초기화 |
| `apps/web/src/components/Auth.tsx` | 로그인(`/login`), 회원가입(`/signup`), 비밀번호 찾기(`/forgot-password`) 화면 |
| `services/backend/app/account.py` | 가입, 로그인, 비밀번호 찾기, 사용자 식별 |
| `services/backend/app/models.py`, `services/backend/migrations` | DB 구조 |
| `services/backend/seeds` | 콘텐츠: 단어 608, 문장 219, 구동사 의미 124, 구동사 시험 350, 이미지 30 |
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

서버를 외부에 열지 않아도 된다. 다른 서버를 쓰려면 `--dart-define=API_URL=https://주소`를 붙인다. 배포된 서버를 쓸 때는 `https://switch-app-pink.vercel.app`을 넣는다(아직 확인하지 않았다).

| 검사 | 명령 |
|---|---|
| 웹 | `apps/web`에서 `npm test`, `npm run typecheck`, `npm run build` |
| 안드로이드 | `apps/mobile`에서 `flutter analyze`, `flutter test`, `flutter build apk --debug` |
| 백엔드 | `docker compose up -d --wait database` 후 `services/backend`에서 `uv run pytest`, `uv run ruff check .` |
| DB 구조 변경 | `DATABASE_URL`을 지정하고 `services/backend`에서 `uv run alembic revision --autogenerate -m "설명"` |

백엔드 테스트는 `switch_test`라는 별도 DB를 만들어 쓰고 지운다. push하면 GitHub Actions가 바뀐 쪽만 검사한다(`web.yml`, `backend.yml`, `android.yml`). 웹이나 백엔드가 바뀌면 Docker 전체 실행도 확인한다(`compose.yml`).

키보드: 스페이스바(입력 중에는 Enter) 정답 확인, 좌우 방향키 이전·다음

## 지금 정해 둔 규칙

- 로그인해야 학습할 수 있다. 로그인 전에는 로그인, 회원가입, 비밀번호 찾기 화면만 나온다. 전에 로그인 없이 쓰던 브라우저에서 가입하면 그 기록이 계정에 이어진다.
- 비밀번호는 argon2id 해시로 저장한다. 이메일이 본인 것인지는 확인하지 않는다.
- 횟수 제한: 로그인은 아이디마다 15분에 20번, IP마다 30번. 가입은 IP마다 1시간에 10번. IP 제한은 배포한 서버에서만 쓴다. AI 채점은 한 사람 하루 300번, 모두 합쳐 1500번까지이고, 넘으면 채점하지 않은 것으로 남긴다.
- 비밀번호 찾기: 이메일로 8자리 인증번호를 보낸다. 10분 동안 한 번만 쓸 수 있고, 5번 틀리면 새로 받아야 하며, 다시 받기는 1분에 한 번이다. 가입하지 않은 이메일이어도 화면은 똑같다. 비밀번호를 바꾸면 모든 기기에서 로그아웃된다.
- 구동사 탭은 학습 카드만 보여 준다(복습할 것 → 새 구동사). 시험은 그 위에 겹쳐 뜨는 창에서, 학습했지만 아직 문제를 안 푼 구동사를 한 문제씩 낸다. 풀 때마다 저장되어 나갔다가 이어서 볼 수 있고, 다 못 보면 다음 날에도 남는다. 홈의 구동사 진행도와 복습 간격은 시험을 본 것으로 센다.
- 구동사 시험은 학습한 구동사를 정답과 섞어 4개까지 힌트로 보여 준다. 이 목록은 힌트 사용으로 세지 않는다.
- 못함·애매함·잘함 평가 대신 이전/다시/다음만 둔다. 다시는 방금 그 문제를 정답을 보기 전으로 되돌려 처음부터 쓰게 한다. 기록에는 처음 채점한 결과가 남는다. 이전은 지난 문제를 정답과 함께 다시 보여 주고, 기록은 바뀌지 않는다.
- 신규 문제: 정답을 확인하고 다음으로 넘긴 적이 없는 문제
- 기본 모드(이어서 학습): 복습할 것 → 새 문제 → 미리 복습 순서로 끊기지 않게 낸다. 미리 복습은 오늘 안 푼 것과 약한 것부터 나오고 간격을 늘리지 않는다.
- 복습은 표현(`expression_group`) 단위다. 같은 표현의 다른 문장이 있으면 안 본 것부터 낸다.
- 복습 간격: 1일 → 3일 → 7일 → 14일 → 30일 → 60일. 틀렸거나 채점하지 못했으면 1일부터 새로 시작하고, 힌트를 보고 맞혔으면 간격을 늘리지 않는다. 그날 0시부터 복습할 수 있다.
- 하루 학습량: 새 문제 영단어 50, 문장 7, 구동사 10, 이미지 5개 + 그날 복습할 것. 탭마다 설정에서 바꾼다. 못 한 새 문제는 다음 날로 넘어가며, 오래 쉬어도 하루치까지만 쌓인다. 같은 문제는 하루에 한 번만 세고, 하루는 한국 시간 기준이다.
- 채점: 네 탭 모두 답을 글로 쓴다. 빈칸은 오답, 정답과 똑같으면 정답이고, 다를 때만 AI에 한 번 물어 맞고 틀림, 고친 문장, 짧은 설명을 정해진 JSON으로 받는다. AI에는 문제, 정답, 쓴 답만 보내고 계정 정보는 보내지 않는다. 그림은 보내지 않아서 이미지 문제는 모범 답안을 보고 짐작해 채점한다.
- AI가 답하지 못하면 영단어는 철자로 정하고, 나머지는 채점하지 않은 것으로 남겨 정답률에서 빼고 내일 다시 낸다.
- 오늘 정답률: 채점한 문제 가운데 맞은 비율이다. 같은 문제를 여러 번 풀면 그날 처음 채점한 결과로 센다. 채점이 없던 때의 기록은 빠진다.
- 콘텐츠는 모두 사람 검수 전이다(`review_status = sample`). 구동사 빈도는 확인하지 않아 순위를 비워 두었다.
- 이미지 30장은 개발용으로 직접 그린 그림이다.

## 꼭 할 일

- [ ] **AI 채점을 오픈소스 LLM으로 옮기기.** 비용 때문에 정한 일이고, 지금은 Gemini 무료 등급을 쓴다. OpenAI와 같은 형식의 서버면 `LLM_BASE_URL`, `LLM_MODELS`, `LLM_API_KEY`만 바꾸면 된다. 옮기기 전에 같은 답들을 두 모델로 채점해 판정이 얼마나 같은지 비교한다.

## 남은 일

- [ ] 콘텐츠를 사람이 검수하고 늘리기. 하루 50개씩이면 단어가 2주 안에 끝난다
- [ ] 배포된 앱에 메일 계정을 연결해 비밀번호 찾기 켜기
- [ ] 안드로이드 앱을 배포된 서버에 연결해 다시 빌드하기. 그다음 스토어용 서명
- [ ] iOS 앱

아직 없는 기능: 로그인한 상태에서 비밀번호 변경, 이메일 확인, 콘텐츠 대량 적재, 비슷한 문장 검사(임베딩), 안드로이드 앱의 구동사 검색
