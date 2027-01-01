import { expect, it } from "vitest";
import { filterSenses, neighbor, nextToLearn, setOf } from "@/domain/senses";
import type { Sense } from "@/domain/types";

const sense = (id: string, verb: string, meaning: string, learned = false, favorite = false): Sense => ({
  id, verb, meaning, learned, favorite, usage: "", separable: true, examples: [],
});
const list = [
  sense("a", "pick up", "데리러 가다", true),
  sense("b", "pick up", "집어 들다", false, true),
  sense("c", "put off", "미루다"),
];
const ids = (x: Sense[]) => x.map((s) => s.id).join("");

it("필터와 검색을 함께 적용한다", () => {
  expect(ids(filterSenses(list, "all", ""))).toBe("abc");
  expect(ids(filterSenses(list, "learned", ""))).toBe("a");
  expect(ids(filterSenses(list, "unlearned", " PICK "))).toBe("b");
  expect(ids(filterSenses(list, "favorite", ""))).toBe("b");
  expect(ids(filterSenses(list, "all", "미루"))).toBe("c");
});

it("목록 끝에서 처음으로 돌아간다", () => {
  expect(neighbor(list, "c", 1).id).toBe("a");
  expect(neighbor(list, "a", -1).id).toBe("c");
  expect(neighbor([list[0]], "a", 1).id).toBe("a");
});

it("네 개씩 묶고, 묶음 안에서 아직 학습하지 않은 것으로 이어 간다", () => {
  const six = [..."abcdef"].map((id) => sense(id, id, id, id === "b"));
  expect(ids(setOf(six, "d"))).toBe("abcd");
  expect(ids(setOf(six, "e"))).toBe("ef");
  expect(nextToLearn(setOf(six, "a"), "a")?.id).toBe("c");
  expect(nextToLearn(setOf(six, "d"), "d")?.id).toBe("a");
  expect(nextToLearn([six[1]], "b")).toBeNull();
});
