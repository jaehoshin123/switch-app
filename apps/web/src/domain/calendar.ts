import type { Day } from "./types";

/** 달력 칸. 1일 앞의 빈칸은 null, 나머지는 YYYY-MM-DD. month는 YYYY-MM, 일요일부터 시작한다. */
export function monthCells(month: string): (string | null)[] {
  const [year, m] = month.split("-").map(Number);
  const blanks = new Date(Date.UTC(year, m - 1, 1)).getUTCDay();
  const length = new Date(Date.UTC(year, m, 0)).getUTCDate();
  return [
    ...Array<null>(blanks).fill(null),
    ...Array.from({ length }, (_, i) => `${month}-${String(i + 1).padStart(2, "0")}`),
  ];
}

export function shiftMonth(month: string, by: number): string {
  const [year, m] = month.split("-").map(Number);
  return new Date(Date.UTC(year, m - 1 + by, 1)).toISOString().slice(0, 7);
}

/** 그날 할 양을 다 했으면 full, 조금이라도 풀었으면 some */
export const levelOf = (day: Day | undefined): "none" | "some" | "full" =>
  !day?.solved ? "none" : day.done >= day.target ? "full" : "some";
