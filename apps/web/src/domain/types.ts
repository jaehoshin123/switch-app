// 백엔드 응답 모양. services/backend/app/schemas.py와 맞춘다.
export type Track = "word" | "sentence" | "exam" | "image";
export type Mode = "new" | "review" | "mixed" | "random";
export type Scope = "learned" | "all" | "review" | "favorite";
export type LearnFilter = "all" | "unlearned" | "learned" | "favorite";

export interface Card {
  id: string;
  prompt: string;
  image: { src: string; alt: string } | null;
  favorite: boolean;
  hint: string | null;
  hintLevel: number;
  /** 활용 시험: 학습한 구동사 중에서 고르는 힌트 */
  learnedVerbs: string[];
  /** 정답을 확인하기 전에는 서버가 보내지 않는다. */
  answer: {
    answers: string[];
    typed: string | null;
    target: { verb: string; meaning: string; form: string | null } | null;
  } | null;
  /** 이전 버튼으로 다시 보는 지난 문제 */
  past: boolean;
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
  filters: Filters;
  today: number;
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
