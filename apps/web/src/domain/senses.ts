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
