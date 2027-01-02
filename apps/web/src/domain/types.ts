// 백엔드 응답 모양. services/backend/app/schemas.py와 맞춘다.
export type Track = "word" | "sentence" | "exam" | "image";
export type Mode = "auto" | "new" | "review" | "mixed" | "random";
export type Scope = "learned" | "all" | "review" | "favorite";
export type LearnFilter = "all" | "unlearned" | "learned" | "favorite";

export interface Card {
  id: string;
  prompt: string;
  image: { src: string; alt: string } | null;
  favorite: boolean;
  hint: string | null;
  hintLevel: number;
  /** 구동사 시험: 학습한 구동사 중에서 고르는 힌트 */
  learnedVerbs: string[];
  /** 정답을 확인하기 전에는 서버가 보내지 않는다. */
  answer: {
    answers: string[];
    typed: string | null;
    /** 채점하지 못했으면 null */
    correct: boolean | null;
    /** 틀린 곳만 고친 영어와 짧은 설명 */
    corrected: string | null;
    note: string | null;
    target: { verb: string; meaning: string; form: string | null; used: boolean[] } | null;
  } | null;
  /** 이전 버튼으로 다시 보는 지난 문제 */
  past: boolean;
  /** 전에 푼 적이 있는 문제 */
  seen: boolean;
}

export interface Filters {
  mode: Mode;
  scope: Scope;
  topic: string | null;
  difficulty: number | null;
  pattern: string | null;
  favoritesOnly: boolean;
  goal: number;
  reviewRatio: number;
}

export interface Study {
  card: Card | null;
  hasPrevious: boolean;
  /** 구동사 학습 카드. 구동사 탭에서 card는 시험 문제다. */
  sense: Sense | null;
  hasPreviousSense: boolean;
  /** 구동사 시험 진행 상황 */
  exam: { done: number; total: number } | null;
  filters: Filters;
  today: number;
  /** 오늘 할 양. 그중 복습할 것과 전날에서 넘어온 새 문제 */
  target: number;
  reviews: number;
  carried: number;
  freshCount: number;
  dueCount: number;
  total: number;
  seenCount: number;
  topics: string[];
  patterns: string[];
  lastTyped: boolean;
}

export interface Sense {
  id: string;
  verb: string;
  meaning: string;
  usage: string;
  separable: boolean;
  examples: { en: string; ko: string }[];
  learned: boolean;
  favorite: boolean;
}

export interface Account {
  /** 로그인하지 않았으면 null */
  profile: { name: string; email: string; username: string; createdAt: string } | null;
  answered: number;
  learned: number;
}

export interface Today {
  track: Track;
  done: number;
  target: number;
  reviews: number;
  carried: number;
}

/** 한 탭의 오늘 결과 */
export interface Result {
  done: number;
  target: number;
  correct: number;
  mistakes: {
    id: string;
    prompt: string;
    image: Card["image"];
    answers: string[];
    typed: string | null;
    corrected: string | null;
    note: string | null;
  }[];
}

export interface Day {
  /** YYYY-MM-DD */
  date: string;
  solved: number;
  done: number;
  target: number;
}

export interface Home {
  day: string;
  today: Today[];
  days: Day[];
}
