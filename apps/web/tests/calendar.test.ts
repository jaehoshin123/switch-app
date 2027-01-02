import { expect, it } from "vitest";
import { levelOf, monthCells, shiftMonth } from "@/domain/calendar";

it("1일의 요일에 맞춰 달력을 채운다", () => {
  const cells = monthCells("2027-01");
  expect(cells.slice(0, 6)).toEqual([null, null, null, null, null, "2027-01-01"]);
  expect(cells.at(-1)).toBe("2027-01-31");
  expect(monthCells("2028-02").at(-1)).toBe("2028-02-29");
});

it("해를 넘겨 달을 옮긴다", () => {
  expect(shiftMonth("2027-01", -1)).toBe("2026-12");
  expect(shiftMonth("2026-12", 1)).toBe("2027-01");
});

it("그날 한 만큼 표시한다", () => {
  const day = (solved: number, done: number, target: number) => ({ date: "2027-01-02", solved, done, target });
  expect(levelOf(undefined)).toBe("none");
  expect(levelOf(day(0, 0, 10))).toBe("none");
  expect(levelOf(day(5, 3, 10))).toBe("some");
  expect(levelOf(day(12, 10, 10))).toBe("full");
});
