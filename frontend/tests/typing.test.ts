import { expect, it } from "vitest";
import { cards } from "@/content";
import { matchWords } from "@/domain/compare";
import { initialState, patchSession, rate, withNext } from "@/domain/engine";

const same = (a: string, t: string) => matchWords(a, t).filter((w) => w.same).map((w) => w.word);

it("대소문자, 문장부호, 둥근 따옴표가 달라도 같은 단어로 본다", () => {
  expect(same("It wasn't that hard.", "it WASN’T, hard")).toEqual(["It", "wasn't", "hard."]);
});

it("순서가 다르거나 없는 단어는 표시하지 않고 원문은 그대로 둔다", () => {
  expect(same("I forgot my wallet.", "wallet my")).toHaveLength(1);
  expect(same("I forgot my wallet.", "...")).toEqual([]);
  expect(matchWords("I forgot my wallet.", "I").map((w) => w.word).join(" ")).toBe("I forgot my wallet.");
});

it("입력한 답을 기록하고 다음 문제에서는 비운다", () => {
  let s = withNext(initialState(), "sentence", cards, 0);
  s = rate(patchSession(s, "sentence", { revealed: true, draft: " Hello " }), "sentence", "good", cards, 0);
  expect(s.attempts[0].typed).toBe("Hello");
  expect(s.sessions.sentence.draft).toBe("");
  s = rate(patchSession(s, "sentence", { revealed: true }), "sentence", "good", cards, 0);
  expect("typed" in s.attempts[1]).toBe(false);
});
