// 내가 쓴 답과 고친 답에서 같은 순서로 겹치는 단어를 찾는다. 나머지가 고친 곳이다.
const normalize = (word: string) =>
  word.normalize("NFKC").toLowerCase().replace(/[‘’]/g, "'").replace(/[^\p{L}\p{N}']/gu, "");

export function matchWords(answer: string, typed: string): { word: string; same: boolean }[] {
  const words = answer.split(/\s+/).filter(Boolean);
  const a = words.map(normalize);
  const b = typed.split(/\s+/).map(normalize).filter(Boolean);
  // 최장 공통 부분열
  const len = Array.from({ length: a.length + 1 }, () => new Array<number>(b.length + 1).fill(0));
  for (let i = a.length - 1; i >= 0; i--)
    for (let j = b.length - 1; j >= 0; j--)
      len[i][j] = a[i] === b[j] ? len[i + 1][j + 1] + 1 : Math.max(len[i + 1][j], len[i][j + 1]);

  const same = new Set<number>();
  for (let i = 0, j = 0; i < a.length && j < b.length; ) {
    if (a[i] === b[j]) { same.add(i); i++; j++; }
    else if (len[i + 1][j] >= len[i][j + 1]) i++;
    else j++;
  }
  return words.map((word, i) => ({ word, same: same.has(i) }));
}
