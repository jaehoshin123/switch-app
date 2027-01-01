import type { LearnFilter, Sense } from "./types";

export function filterSenses(senses: Sense[], filter: LearnFilter, query: string): Sense[] {
  const q = query.trim().toLowerCase();
  return senses.filter((x) => {
    if (filter === "learned" && !x.learned) return false;
    if (filter === "unlearned" && x.learned) return false;
    if (filter === "favorite" && !x.favorite) return false;
    return !q || x.verb.includes(q) || x.meaning.includes(q);
  });
}

/** 목록에서 앞뒤 의미. 끝에서는 처음으로 돌아간다. */
export function neighbor(list: Sense[], id: string, step: 1 | -1): Sense {
  return list[(list.findIndex((x) => x.id === id) + step + list.length) % list.length];
}

export const SET_SIZE = 4;

/** 이 의미가 든 묶음. 등록된 순서대로 나누고, 묶음을 모두 학습하면 활용 시험을 볼 수 있다. */
export function setOf(senses: Sense[], id: string): Sense[] {
  const start = Math.floor(senses.findIndex((x) => x.id === id) / SET_SIZE) * SET_SIZE;
  return senses.slice(start, start + SET_SIZE);
}

/** 학습을 마친 뒤 이어서 볼 의미. 묶음에 남은 것이 없으면 null */
export function nextToLearn(set: Sense[], id: string): Sense | null {
  const at = set.findIndex((x) => x.id === id);
  return [...set.slice(at + 1), ...set.slice(0, at)].find((x) => !x.learned) ?? null;
}
