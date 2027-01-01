import { existsSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { cards, senses } from "@/content";
import { completeSense, filteredSenses, initialState, patchSession, pickNext, rate, todayCount, withNext } from "@/domain/engine";
import type { Mode, StudyState, Track } from "@/domain/types";

const NOW = new Date(2027, 0, 5, 12).getTime();
const MIN = 60_000;
const DAY = 24 * 60 * MIN;
const count = (t: Track) => cards.filter((c) => c.track === t).length;
const start = (track: Track, mode: Mode = "new", s = initialState()) =>
  withNext(patchSession(s, track, { mode }), track, cards, NOW);
const answer = (s: StudyState, t: Track, r: "again" | "hard" | "good", now = NOW) =>
  rate(patchSession(s, t, { revealed: true }), t, r, cards, now);

describe("신규", () => {
  it("모든 카드를 한 번씩만 내고, 부족하면 이미 푼 문제를 섞지 않는다", () => {
    let s = start("sentence");
    const seen: string[] = [];
    while (s.sessions.sentence.currentId) {
      seen.push(s.sessions.sentence.currentId);
      s = answer(s, "sentence", "again");
    }
    expect(seen).toHaveLength(count("sentence"));
    expect(new Set(seen).size).toBe(seen.length);
    expect(pickNext(s, "sentence", cards, NOW + 30 * DAY)).toBeNull();
  });

  it("정답을 보기 전에는 평가되지 않는다", () => {
    const s = start("sentence");
    expect(rate(s, "sentence", "good", cards, NOW)).toBe(s);
  });

  it("같은 표현 묶음이 연달아 나오지 않는다", () => {
    let s = start("exam");
    s = patchSession(s, "exam", { currentId: "e02" });
    for (let i = 0; i < 50; i++) expect(answer(s, "exam", "good").sessions.exam.currentId).not.toBe("e03");
  });
});

describe("복습", () => {
  it("예정 시간이 된 카드만 나온다", () => {
    let s = start("sentence");
    const id = s.sessions.sentence.currentId;
    s = patchSession(answer(s, "sentence", "again"), "sentence", { mode: "review" });
    expect(pickNext(s, "sentence", cards, NOW + 9 * MIN)).toBeNull();
    expect(pickNext(s, "sentence", cards, NOW + 10 * MIN)?.id).toBe(id);
  });

  it("잘함이 이어지면 1, 3, 7일로 늘고 못함이면 처음으로 돌아간다", () => {
    let s = start("sentence");
    const id = s.sessions.sentence.currentId!;
    const again = (r: "again" | "good") => {
      s = answer(patchSession(s, "sentence", { currentId: id }), "sentence", r);
      return s.cards[id].nextReviewAt - NOW;
    };
    expect([again("good"), again("good"), again("good")]).toEqual([DAY, 3 * DAY, 7 * DAY]);
    expect(again("again")).toBe(10 * MIN);
    expect(again("good")).toBe(DAY);
  });

  it("혼합은 비율에 따라 신규와 복습을 고른다", () => {
    let s = start("sentence");
    const id = s.sessions.sentence.currentId;
    s = patchSession(answer(s, "sentence", "again"), "sentence", { mode: "mixed" });
    const later = NOW + DAY;
    expect(pickNext(s, "sentence", cards, later, () => 0)?.id).toBe(id);
    expect(pickNext(s, "sentence", cards, later, () => 0.9)?.id).not.toBe(id);
  });
});

it("전체 랜덤은 같은 세션에서 반복하지 않는다", () => {
  let s = start("image", "random");
  const seen = new Set<string>();
  while (s.sessions.image.currentId) {
    expect(seen.has(s.sessions.image.currentId)).toBe(false);
    seen.add(s.sessions.image.currentId);
    s = answer(s, "image", "good");
  }
  expect(seen.size).toBe(count("image"));
});

it("오늘 학습량은 같은 문제를 한 번만 세고 날짜가 바뀌면 0이 된다", () => {
  let s = start("sentence");
  const id = s.sessions.sentence.currentId;
  s = answer(s, "sentence", "again");
  s = answer(patchSession(s, "sentence", { currentId: id }), "sentence", "good");
  expect(todayCount(s, "sentence", NOW)).toBe(1);
  expect(todayCount(s, "image", NOW)).toBe(0);
  expect(todayCount(s, "sentence", NOW + DAY)).toBe(0);
});

describe("구동사", () => {
  it("의미별로 따로 완료된다", () => {
    const s = completeSense(initialState(), "pick-up-1", senses, NOW);
    expect(s.senses["pick-up-1"].learnedAt).toBe(NOW);
    expect(s.senses["pick-up-2"]).toBeUndefined();
    expect(s.learn.senseId).toBe("pick-up-2");
  });

  it("미학습 필터에서 완료하면 다음 의미로 넘어간다", () => {
    let s = initialState();
    s = { ...s, learn: { ...s.learn, filter: "unlearned" } };
    s = completeSense(s, "pick-up-1", senses, NOW);
    expect(filteredSenses(s, senses)[0].id).toBe("pick-up-2");
  });

  it("시험은 학습한 구동사를 먼저 낸다", () => {
    const s = completeSense(initialState(), "get-over-1", senses, NOW);
    expect(pickNext(s, "exam", cards, NOW)?.senseId).toBe("get-over-1");
  });

  it("힌트를 쓰거나 목표 구동사를 안 쓰면 의미 숙련도가 오르지 않는다", () => {
    const base = patchSession(start("exam"), "exam", { currentId: "e13" });
    const run = (p: object) => answer(patchSession(base, "exam", p), "exam", "good").senses["get-over-1"]?.mastery;
    expect(run({ usedTarget: true })).toBe(1);
    expect(run({ usedTarget: true, hint: 1 })).toBeUndefined();
    expect(run({ usedTarget: false })).toBeUndefined();
  });
});

describe("예시 콘텐츠", () => {
  it("ID와 문장이 겹치지 않고 연결이 올바르다", () => {
    expect(new Set(cards.map((c) => c.id)).size).toBe(cards.length);
    const prompts = cards.filter((c) => !c.image).map((c) => c.prompt);
    expect(new Set(prompts).size).toBe(prompts.length);
    for (const c of cards) {
      expect(c.answers.length).toBeGreaterThanOrEqual(2);
      if (c.track === "exam") expect(senses.some((x) => x.id === c.senseId)).toBe(true);
      if (c.image) expect(existsSync(`public${c.image.src}`)).toBe(true);
    }
    for (const x of senses) expect(cards.some((c) => c.senseId === x.id)).toBe(true);
  });
});
