import { expect, it } from "vitest";
import { filterSenses } from "@/domain/senses";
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
