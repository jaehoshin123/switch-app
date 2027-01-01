// 출제·복습 규칙. 화면과 저장소를 모르는 순수 함수만 둔다(서버/앱 확장 시 재사용 기준).
import type { Card, Rating, Sense, Session, StudyState, Track } from "./types";

export const ALL = "전체";
const MINUTE = 60_000;
const DAY = 24 * 60 * MINUTE;
const GROUP_GAP = 3;

const newSession = (): Session => ({
  mode: "new",
  scope: "learned",
  topic: ALL,
  difficulty: 0,
  pattern: ALL,
  favoritesOnly: false,
  currentId: null,
  revealed: false,
  hint: 0,
  usedTarget: false,
  draft: "",
  seen: [],
});

export const initialState = (): StudyState => ({
  version: 1,
  cards: {},
  senses: {},
  favorites: [],
  senseFavorites: [],
  attempts: [],
  goals: { sentence: 1000, exam: 200, image: 100 },
  reviewRatio: 30,
  sessions: { sentence: newSession(), exam: newSession(), image: newSession() },
  verbTab: "learn",
  learn: { senseId: null, filter: "all", query: "" },
});

export const isDue = (s: StudyState, id: string, now: number) =>
  !!s.cards[id] && s.cards[id].nextReviewAt <= now;

/** 현재 필터에 맞는 카드 */
export function filteredCards(s: StudyState, track: Track, cards: Card[]): Card[] {
  const f = s.sessions[track];
  return cards.filter(
    (c) =>
      c.track === track &&
      (f.topic === ALL || c.topic === f.topic) &&
      (f.difficulty === 0 || c.difficulty === f.difficulty) &&
      (f.pattern === ALL || c.pattern === f.pattern) &&
      (!f.favoritesOnly || s.favorites.includes(c.id)),
  );
}

function choose(s: StudyState, track: Track, pool: Card[], cards: Card[], rng: () => number) {
  if (!pool.length) return null;
  const recent = s.attempts.filter((a) => a.track === track).slice(-GROUP_GAP);
  const groups = new Set(recent.map((a) => cards.find((c) => c.id === a.cardId)?.group));
  const spaced = pool.filter((c) => !groups.has(c.group));
  const from = spaced.length ? spaced : pool;
  return from[Math.floor(rng() * from.length)];
}

/** 다음 문제를 고른다. 조건에 맞는 문제가 없으면 null(다른 문제를 몰래 섞지 않는다). */
export function pickNext(
  s: StudyState,
  track: Track,
  cards: Card[],
  now: number,
  rng: () => number = Math.random,
): Card | null {
  const session = s.sessions[track];
  const pool = filteredCards(s, track, cards);
  const fresh = pool.filter((c) => !s.cards[c.id]);
  const due = pool.filter((c) => isDue(s, c.id, now));
  const pick = (from: Card[]) => choose(s, track, from, cards, rng);
  const pickDue = () => {
    const weakest = Math.min(...due.map((c) => s.cards[c.id].mastery));
    return pick(due.filter((c) => s.cards[c.id].mastery === weakest));
  };

  if (track === "exam") {
    if (session.scope === "review") return pickDue();
    if (session.scope === "favorite")
      return pick(
        pool.filter(
          (c) =>
            !session.seen.includes(c.id) &&
            (s.favorites.includes(c.id) || s.senseFavorites.includes(c.senseId!)),
        ),
      );
    const open = [...due, ...fresh];
    if (session.scope === "all") return pick(open);
    // 학습 완료한 구동사를 먼저, 다 풀었으면 나머지
    return pick(open.filter((c) => s.senses[c.senseId!]?.learnedAt)) ?? pick(open);
  }

  switch (session.mode) {
    case "new":
      return pick(fresh);
    case "review":
      return pickDue();
    case "random":
      return pick(pool.filter((c) => !session.seen.includes(c.id)));
    case "mixed":
      return rng() * 100 < s.reviewRatio ? (pickDue() ?? pick(fresh)) : (pick(fresh) ?? pickDue());
  }
}

export function withNext(
  s: StudyState,
  track: Track,
  cards: Card[],
  now: number,
  rng?: () => number,
): StudyState {
  const card = pickNext(s, track, cards, now, rng);
  return patchSession(s, track, {
    currentId: card?.id ?? null,
    revealed: false,
    hint: 0,
    usedTarget: false,
    draft: "",
  });
}

export const patchSession = (s: StudyState, track: Track, patch: Partial<Session>): StudyState => ({
  ...s,
  sessions: { ...s.sessions, [track]: { ...s.sessions[track], ...patch } },
});

/** 못함 10분, 애매함 4시간(당일), 잘함 1일 → 3일 → 7일 → 14일 */
export function schedule(rating: Rating, mastery: number, now: number) {
  if (rating === "again") return { mastery: 0, nextReviewAt: now + 10 * MINUTE };
  if (rating === "hard") return { mastery: Math.min(mastery, 1), nextReviewAt: now + 4 * 60 * MINUTE };
  const days = [1, 3, 7, 14];
  return { mastery: mastery + 1, nextReviewAt: now + days[Math.min(mastery, 3)] * DAY };
}

/** 자가 평가를 기록하고 다음 문제로 넘어간다. 정답 공개 전에는 아무 일도 하지 않는다. */
export function rate(
  s: StudyState,
  track: Track,
  rating: Rating,
  cards: Card[],
  now: number,
  rng?: () => number,
): StudyState {
  const session = s.sessions[track];
  const card = cards.find((c) => c.id === session.currentId);
  if (!card || !session.revealed) return s;

  const prev = s.cards[card.id];
  const next: StudyState = {
    ...s,
    cards: {
      ...s.cards,
      [card.id]: {
        firstSeenAt: prev?.firstSeenAt ?? now,
        lastSeenAt: now,
        attempts: (prev?.attempts ?? 0) + 1,
        successes: (prev?.successes ?? 0) + (rating === "good" ? 1 : 0),
        ...schedule(rating, prev?.mastery ?? 0, now),
      },
    },
    attempts: [
      ...s.attempts,
      {
        cardId: card.id,
        track,
        at: now,
        rating,
        hintUsed: session.hint > 0,
        usedTarget: track === "exam" ? session.usedTarget : null,
        ...(session.draft.trim() && { typed: session.draft.trim() }),
      },
    ],
  };
  // 문장 숙련도와 별개로, 목표 구동사를 힌트 없이 썼을 때만 의미 숙련도를 올린다.
  if (card.senseId && rating === "good" && session.usedTarget && session.hint === 0) {
    const sense = s.senses[card.senseId] ?? { learnedAt: null, mastery: 0 };
    next.senses = { ...s.senses, [card.senseId]: { ...sense, mastery: sense.mastery + 1 } };
  }
  return withNext(
    patchSession(next, track, { seen: [...session.seen, card.id] }),
    track,
    cards,
    now,
    rng,
  );
}

/** 사용자 시간대 기준 오늘 푼 문제 수. 같은 문제는 한 번만 센다. */
export function todayCount(s: StudyState, track: Track, now: number) {
  const start = new Date(now);
  start.setHours(0, 0, 0, 0);
  return new Set(
    s.attempts.filter((a) => a.track === track && a.at >= start.getTime()).map((a) => a.cardId),
  ).size;
}

export function filteredSenses(s: StudyState, senses: Sense[]): Sense[] {
  const q = s.learn.query.trim().toLowerCase();
  return senses.filter((x) => {
    const learned = !!s.senses[x.id]?.learnedAt;
    if (s.learn.filter === "learned" && !learned) return false;
    if (s.learn.filter === "unlearned" && learned) return false;
    if (s.learn.filter === "favorite" && !s.senseFavorites.includes(x.id)) return false;
    return !q || x.verb.includes(q) || x.meaning.includes(q);
  });
}

/** 학습 완료를 저장하고 목록의 다음 의미로 이동한다. */
export function completeSense(s: StudyState, id: string, senses: Sense[], now: number): StudyState {
  const list = filteredSenses(s, senses);
  const next = list.length > 1 ? list[(list.findIndex((x) => x.id === id) + 1) % list.length] : null;
  const prev = s.senses[id];
  return {
    ...s,
    senses: { ...s.senses, [id]: { mastery: prev?.mastery ?? 0, learnedAt: prev?.learnedAt ?? now } },
    learn: { ...s.learn, senseId: next?.id ?? id },
  };
}

export const toggle = (list: string[], id: string) =>
  list.includes(id) ? list.filter((x) => x !== id) : [...list, id];
