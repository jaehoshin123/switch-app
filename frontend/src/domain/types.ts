export type Track = "sentence" | "exam" | "image";
export type Rating = "again" | "hard" | "good";
export type Mode = "new" | "review" | "mixed" | "random";
export type ExamScope = "learned" | "all" | "review" | "favorite";
export type LearnFilter = "all" | "unlearned" | "learned" | "favorite";

export interface Card {
  id: string;
  track: Track;
  /** 한국어 문장. 이미지 카드는 짧은 안내문. */
  prompt: string;
  answers: string[];
  topic: string;
  difficulty: 1 | 2 | 3;
  pattern: string;
  /** 비슷한 표현끼리 묶어 연달아 나오지 않게 한다. */
  group: string;
  /** 활용 시험: 목표 구동사 의미와 활용 형태 */
  senseId?: string;
  form?: string;
  image?: { src: string; alt: string; source: string };
}

export interface Sense {
  id: string;
  verb: string;
  meaning: string;
  usage: string;
  separable: boolean;
  examples: { en: string; ko: string }[];
}

export interface CardProgress {
  firstSeenAt: number;
  lastSeenAt: number;
  attempts: number;
  successes: number;
  mastery: number;
  nextReviewAt: number;
}

export interface SenseProgress {
  learnedAt: number | null;
  mastery: number;
}

export interface Attempt {
  cardId: string;
  track: Track;
  at: number;
  rating: Rating;
  hintUsed: boolean;
  usedTarget: boolean | null;
  /** 직접 입력한 영어. 입력하지 않았으면 없다. */
  typed?: string;
}

export interface Session {
  mode: Mode;
  scope: ExamScope;
  topic: string;
  difficulty: number;
  pattern: string;
  favoritesOnly: boolean;
  currentId: string | null;
  revealed: boolean;
  /** 0 없음, 1 첫 글자, 2 구동사 전체 */
  hint: 0 | 1 | 2;
  usedTarget: boolean;
  /** 지금 문제에 입력 중인 영어 */
  draft: string;
  /** 전체 랜덤·즐겨찾기에서 같은 세션 안의 재출제를 막는다. */
  seen: string[];
}

export interface StudyState {
  version: 1;
  cards: Record<string, CardProgress>;
  senses: Record<string, SenseProgress>;
  favorites: string[];
  senseFavorites: string[];
  attempts: Attempt[];
  goals: Record<Track, number>;
  /** 혼합 모드에서 복습이 나오는 비율(%) */
  reviewRatio: number;
  sessions: Record<Track, Session>;
  verbTab: "learn" | "exam";
  learn: { senseId: string | null; filter: LearnFilter; query: string };
}
