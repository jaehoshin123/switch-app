import type { Track } from "@/domain/types";

export const TRACKS: Record<Track, { label: string; href: string }> = {
  word: { label: "영단어", href: "/words" },
  sentence: { label: "문장 한영 전환", href: "/sentences" },
  exam: { label: "구동사", href: "/phrasal-verbs" },
  image: { label: "이미지 전환", href: "/images" },
};
