import { expect, it } from "vitest";
import { matchWords, sameAsAny } from "@/domain/compare";

const same = (a: string, t: string) => matchWords(a, t).filter((w) => w.same).map((w) => w.word);

it("대소문자, 문장부호, 둥근 따옴표가 달라도 같은 단어로 본다", () => {
  expect(same("It wasn't that hard.", "it WASN’T, hard")).toEqual(["It", "wasn't", "hard."]);
});

it("순서가 다르거나 없는 단어는 표시하지 않고 원문은 그대로 둔다", () => {
  expect(same("I forgot my wallet.", "wallet my")).toHaveLength(1);
  expect(same("I forgot my wallet.", "...")).toEqual([]);
  expect(matchWords("I forgot my wallet.", "I").map((w) => w.word).join(" ")).toBe("I forgot my wallet.");
});

it("영단어는 정답 중 하나와 같으면 맞은 것으로 본다", () => {
  expect(sameAsAny(["postpone", "put off"], " Put  off ")).toBe(true);
  expect(sameAsAny(["postpone", "put off"], "postpon")).toBe(false);
});
