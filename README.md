# Switch

[![CI](https://github.com/jaehoshin123/switch-app/actions/workflows/ci.yml/badge.svg)](https://github.com/jaehoshin123/switch-app/actions/workflows/ci.yml)

아는 영어를 바로 말로 꺼내는 연습 앱. 지금은 첫 단계로, 예시 데이터로 동작하는 웹 화면만 있다.

![한영 전환에서 내 답과 정답을 비교하는 화면](docs/typing-compare.jpg)

## 실행

Node.js 20.9 이상이 필요하다.

```powershell
cd frontend
npm install
npm run dev
```

브라우저에서 http://localhost:3000 을 연다.

push하면 GitHub Actions가 테스트, 타입 검사, 빌드를 자동으로 돌리고, `main`이 모두 통과하면 GitHub Pages(https://jaehoshin123.github.io/switch-app/)에 배포한다(`.github/workflows/ci.yml`).

직접 검사: `npm test`(출제·복습 규칙), `npm run typecheck`, `npm run build`

한영 전환에서는 영어를 직접 입력할 수 있고(선택), 정답 화면에서 내 답과 비교된다. 입력한 답은 학습 기록에 함께 저장된다. 겹치는 단어 표시는 채점이 아니다.

키보드: 스페이스바(입력 중에는 Enter) 정답 확인, 1·2·3 못함·애매함·잘함, 구동사 학습에서 좌우 방향키 이동

## 구조

| 위치 | 내용 |
|---|---|
| `frontend/src/domain` | 출제, 복습 간격, 학습량 계산. 화면과 무관한 순수 함수 |
| `frontend/src/content` | 예시 문장 30, 구동사 의미 12, 활용 시험 14, 이미지 4 |
| `frontend/src/store` | 학습 기록 저장. 지금은 브라우저 localStorage |
| `frontend/src/components`, `src/app` | 화면 |

## 임시로 정한 것

- 로그인 없음. 기록은 사용하는 브라우저에만 남는다. 배포된 주소와 localhost의 기록도 서로 다르다.
- 신규 문제: 자가 평가를 한 번도 하지 않은 문제. 문제를 보기만 한 것은 신규로 남는다.
- 복습 간격: 못함 10분, 애매함 4시간, 잘함 1일 → 3일 → 7일 → 14일
- 하루 목표 기본값: 한영 1,000 / 활용 시험 200 / 이미지 100. 같은 문제는 하루에 한 번만 센다.
- 콘텐츠는 모두 사람 검수 전이다. 구동사 빈도는 확인하지 않아 순위를 표시하지 않는다.
- 이미지 4장은 개발용으로 직접 그린 그림이다.

## 아직 없는 것

FastAPI 서버, PostgreSQL, 로그인, 콘텐츠 적재 작업, Docker, 서버 배포, iOS/Android 앱
