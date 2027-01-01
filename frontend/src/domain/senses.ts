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
