// 내가 쓴 문장과 모범 답안에서 같은 순서로 겹치는 단어를 찾는다. 채점이 아니라 눈으로 비교하기 위한 표시다.
const normalize = (word: string) =>
  word.normalize("NFKC").toLowerCase().replace(/[‘’]/g, "'").replace(/[^\p{L}\p{N}']/gu, "");

/** 대소문자와 띄어쓰기 차이는 무시하고 정답 중 하나와 같은지 본다. */
export const sameAsAny = (answers: string[], typed: string) => {
  const flat = (text: string) => text.split(/[\s-]+/).map(normalize).join("");
  return answers.some((a) => flat(a) === flat(typed));
};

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
