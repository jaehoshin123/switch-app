"use client";

// 학습 기록 저장소. 지금은 이 브라우저(localStorage)에만 저장한다.
// 로그인과 서버가 생기면 load/save만 API 호출로 바꾸면 된다.
import { useSyncExternalStore } from "react";
import { initialState } from "@/domain/engine";
import type { StudyState, Track } from "@/domain/types";

const KEY = "switch.study.v1";
const listeners = new Set<() => void>();
let state: StudyState | null = null;

function load(): StudyState {
  const base = initialState();
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) ?? "null");
    if (saved?.version !== 1) return base;
    // 나중에 추가된 항목은 기본값으로 채운다.
    const sessions = { ...base.sessions };
    for (const t of Object.keys(sessions) as Track[]) sessions[t] = { ...sessions[t], ...saved.sessions?.[t] };
    return { ...base, ...saved, sessions };
  } catch {
    return base;
  }
}

const getSnapshot = () => (state ??= load());

const emit = () => listeners.forEach((l) => l());

// 다른 창에서 바뀐 기록을 받아 덮어쓰기를 막는다.
function onStorage(e: StorageEvent) {
  if (e.key !== KEY && e.key !== null) return;
  state = load();
  emit();
}

function subscribe(listener: () => void) {
  if (!listeners.size) window.addEventListener("storage", onStorage);
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
    if (!listeners.size) window.removeEventListener("storage", onStorage);
  };
}

export function update(fn: (s: StudyState) => StudyState) {
  const next = fn(getSnapshot());
  if (next === state) return;
  state = next;
  try {
    localStorage.setItem(KEY, JSON.stringify(next));
  } catch {
    // 저장 공간이 막혀 있어도 이번 화면에서는 계속 학습할 수 있다.
  }
  emit();
}

/** 서버 렌더링 중에는 null */
export const useStudy = () => useSyncExternalStore(subscribe, getSnapshot, () => null);
