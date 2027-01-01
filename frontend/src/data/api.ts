"use client";

// 서버 데이터. 탭을 오가도 바로 보이도록 마지막 응답을 들고 있다가 새 응답으로 바꾼다.
import { useCallback, useEffect, useState, useSyncExternalStore } from "react";
import type { Filters, Rating, Sense, Study, Track } from "@/domain/types";

class ApiError extends Error {
  constructor(readonly status: number) {
    super(`API ${status}`);
  }
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method,
    cache: "no-store",
    signal: AbortSignal.timeout(10_000),
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!response.ok) throw new ApiError(response.status);
  return (response.status === 204 ? undefined : await response.json()) as T;
}

const cache = new Map<string, unknown>();
const listeners = new Set<() => void>();
const subscribe = (listener: () => void) => {
  listeners.add(listener);
  return () => void listeners.delete(listener);
};
const store = (path: string, value: unknown) => {
  cache.set(path, value);
  listeners.forEach((l) => l());
};

// 요청을 보낸 순서대로 처리해, 늦게 온 옛 응답이 새 화면을 덮지 않게 한다.
let queue: Promise<unknown> = Promise.resolve();
const enqueue = <T,>(job: () => Promise<T>) => {
  const result = queue.then(job);
  queue = result.catch(() => {});
  return result;
};

function useResource<T>(path: string) {
  const data = useSyncExternalStore(subscribe, () => cache.get(path) as T | undefined, () => undefined);
  const [failed, setFailed] = useState(false);

  const run = useCallback(
    (job: () => Promise<T>) =>
      enqueue(async () => {
        try {
          store(path, await job());
          setFailed(false);
        } catch (error) {
          // 다른 창에서 문제가 바뀌었으면 지금 상태를 다시 받는다.
          if (!(error instanceof ApiError && error.status === 409)) return setFailed(true);
          try {
            store(path, await request<T>("GET", path));
          } catch {
            setFailed(true);
          }
        }
      }),
    [path],
  );

  const reload = useCallback(() => run(() => request<T>("GET", path)), [run, path]);

  // 다시 돌아왔을 때와 1분마다 오늘 학습량과 복습 예정을 맞춘다.
  useEffect(() => {
    void reload();
    const refresh = () => {
      if (document.visibilityState === "visible") void reload();
    };
    const timer = setInterval(refresh, 60_000);
    document.addEventListener("visibilitychange", refresh);
    return () => {
      clearInterval(timer);
      document.removeEventListener("visibilitychange", refresh);
    };
  }, [reload]);

  return { data, failed, reload, run };
}

export function useStudy(track: Track) {
  const path = `/study/${track}`;
  const { data, failed, reload, run } = useResource<Study>(path);
  const send = (method: string, action: string, body?: unknown) =>
    run(() => request<Study>(method, `${path}/${action}`, body));
  return {
    study: data,
    failed,
    reload,
    setFilters: (filters: Partial<Filters>) => send("PATCH", "filters", filters),
    restart: () => send("POST", "restart"),
    hint: (cardId: string) => send("POST", "hint", { cardId }),
    reveal: (cardId: string, typed: string) => send("POST", "reveal", { cardId, typed }),
    rate: (cardId: string, rating: Rating, usedTarget: boolean) =>
      send("POST", "rate", { cardId, rating, usedTarget }),
    setFavorite: (cardId: string, on: boolean) =>
      run(async () => {
        await request("PUT", `/favorites/cards/${encodeURIComponent(cardId)}`, { on });
        return request<Study>("GET", path);
      }),
  };
}

export function useSenses() {
  const path = "/senses";
  const { data, failed, reload, run } = useResource<Sense[]>(path);
  const change = (url: string, body?: unknown) =>
    run(async () => {
      await request("PUT", url, body);
      return request<Sense[]>("GET", path);
    });
  return {
    senses: data,
    failed,
    reload,
    complete: (id: string) => change(`/senses/${encodeURIComponent(id)}/learned`),
    setFavorite: (id: string, on: boolean) => change(`/favorites/senses/${encodeURIComponent(id)}`, { on }),
  };
}

/** 모든 기록을 지운다. 실패하면 false */
export const resetProgress = () =>
  enqueue(async () => {
    try {
      await request("DELETE", "/progress");
      return true;
    } catch {
      return false;
    }
  });
