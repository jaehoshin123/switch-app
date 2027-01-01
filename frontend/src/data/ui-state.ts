"use client";

// 이 브라우저에서 보던 위치와 입력 중인 내용. 학습 기록은 서버에 있다.
import { useSyncExternalStore } from "react";
import type { LearnFilter, Track } from "@/domain/types";

interface Work {
  cardId: string;
  draft: string;
  usedTarget: boolean;
}

interface UiState {
  verbTab: "learn" | "exam";
  learn: { senseId: string | null; filter: LearnFilter; query: string };
  /** 탭마다 지금 문제에서 입력하던 내용 */
  work: Partial<Record<Track, Work>>;
}

const KEY = "switch.ui.v1";
const initial: UiState = {
  verbTab: "learn",
  learn: { senseId: null, filter: "all", query: "" },
  work: {},
};
const listeners = new Set<() => void>();
let state: UiState | null = null;

function snapshot(): UiState {
  if (state) return state;
  try {
    state = { ...initial, ...JSON.parse(localStorage.getItem(KEY) ?? "{}") };
  } catch {
    state = initial;
  }
  return state!;
}

export function updateUi(fn: (s: UiState) => UiState) {
  state = fn(snapshot());
  try {
    localStorage.setItem(KEY, JSON.stringify(state));
  } catch {
    // 저장이 막혀 있어도 이번 화면에서는 계속 쓸 수 있다.
  }
  listeners.forEach((l) => l());
}

const subscribe = (listener: () => void) => {
  listeners.add(listener);
  return () => void listeners.delete(listener);
};

/** 서버 렌더링 중에는 null */
export const useUi = () => useSyncExternalStore(subscribe, snapshot, () => null);

export const workFor = (ui: UiState | null, track: Track, cardId: string): Work =>
  ui?.work[track]?.cardId === cardId ? ui.work[track] : { cardId, draft: "", usedTarget: false };

export const patchWork = (track: Track, cardId: string, patch: Partial<Work>) =>
  updateUi((s) => ({ ...s, work: { ...s.work, [track]: { ...workFor(s, track, cardId), ...patch } } }));
