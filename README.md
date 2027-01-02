# Switch

아는 영어를 바로 꺼내 쓰는 연습 앱입니다. 한국어나 그림을 보고 영어로 쓰면, AI가 맞았는지 틀렸는지와 고칠 점을 알려 줍니다.

**https://switch-app-pink.vercel.app**

## 기능

- **영단어**: 한국어 뜻을 보고 영단어를 씁니다.
- **문장 한영 전환**: 한국어 문장을 영어로 바꿔 씁니다.
- **구동사**: 뜻과 예문이 있는 카드로 배우고, 배운 구동사로 시험을 봅니다.
- **이미지 전환**: 그림을 보고 영어로 설명합니다.
- **AI 채점**: 정답과 달라도 뜻과 문법이 맞으면 정답으로 하고, 틀리면 고친 문장과 이유를 보여 줍니다.
- **복습**: 틀린 문제는 다음 날, 맞힌 문제는 간격을 늘려 가며 다시 나옵니다.
- **홈**: 오늘의 학습 현황, 학습 달력, 정답률과 오답을 봅니다.

## 기술 스택

| 부분 | 기술 |
|---|---|
| 웹 | Next.js, React, TypeScript |
| 안드로이드 | Flutter |
| 백엔드 | Python, FastAPI, SQLAlchemy |
| DB | PostgreSQL (Neon) |
| AI 채점 | Google Gemini Flash-Lite |
| CI | GitHub Actions |
| 배포 | Vercel |

## 구성

```mermaid
flowchart LR
  web["웹 (Next.js)"] --> api["백엔드 (FastAPI)"]
  app["안드로이드 (Flutter)"] --> api
  api --> db[("PostgreSQL")]
  api --> ai["Gemini"]
```

- **모노레포**: 웹과 앱은 `apps/`, 백엔드는 `services/`에 있습니다.
- **API**: 웹과 안드로이드 앱이 같은 백엔드를 씁니다. 문제 고르기, 복습 일정, 채점은 백엔드가 합니다.
- **AI**: 정답과 다르게 쓴 답만 Gemini에 보내고, 결과를 정해진 JSON 형식으로 받습니다.
- **CI**: `main`에 올리면 바뀐 부분만 골라 테스트와 빌드를 합니다. 웹, 백엔드, 안드로이드를 따로 검사하고, 웹과 백엔드는 Docker로 함께 켜지는지도 봅니다.
- **배포**: `main`에 올리면 Vercel이 웹과 백엔드를 자동으로 배포합니다.
