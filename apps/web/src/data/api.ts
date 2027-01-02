"use client";

// 서버 데이터. 탭을 오가도 바로 보이도록 마지막 응답을 들고 있다가 새 응답으로 바꾼다.
import { useCallback, useEffect, useState, useSyncExternalStore } from "react";
import type { Account, Filters, Home, Result, Sense, Study, Track } from "@/domain/types";

class ApiError extends Error {
  constructor(readonly status: number, detail?: unknown) {
    super(typeof detail === "string" ? detail : `API ${status}`);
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
  if (!response.ok) throw new ApiError(response.status, (await response.json().catch(() => null))?.detail);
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
          // 로그인이 풀렸으면 계정 상태를 다시 받아 로그인 화면으로 보낸다.
          if (error instanceof ApiError && error.status === 401) {
            const account = await request<Account>("GET", "/account").catch(() => null);
            return account ? store("/account", account) : setFailed(true);
          }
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
    previous: () => send("POST", "previous"),
    next: (cardId: string) => send("POST", "next", { cardId }),
    /** 정답을 보기 전으로 돌아간다. */
    retry: (cardId: string) => send("POST", "retry", { cardId }),
    /** 구동사 카드를 다음으로 넘긴다. */
    learned: (senseId: string) => send("POST", "learned", { senseId }),
    previousSense: () => send("POST", "previous-sense"),
    showSense: (senseId: string) => send("POST", "sense", { senseId }),
    setSenseFavorite: (senseId: string, on: boolean) =>
      run(async () => {
        await request("PUT", `/favorites/senses/${encodeURIComponent(senseId)}`, { on });
        return request<Study>("GET", path);
      }),
    setFavorite: (cardId: string, on: boolean) =>
      run(async () => {
        await request("PUT", `/favorites/cards/${encodeURIComponent(cardId)}`, { on });
        return request<Study>("GET", path);
      }),
  };
}

export function useSenses() {
  const { data, failed, reload } = useResource<Sense[]>("/senses");
  return { senses: data, failed, reload };
}

/** month는 YYYY-MM. 없으면 이번 달 */
export function useHome(month: string | null) {
  const { data, failed, reload } = useResource<Home>(month ? `/home?month=${month}` : "/home");
  return { home: data, failed, reload };
}

/** 한 탭에서 오늘 맞고 틀린 문제 */
export function useResult(track: Track) {
  const { data, failed, reload } = useResource<Result>(`/home/${track}`);
  return { result: data, failed, reload };
}

/** 실패했을 때 보여 줄 문장 */
const problem = (error: unknown) => {
  if (error instanceof ApiError && [400, 401, 409, 429].includes(error.status)) return error.message;
  if (error instanceof ApiError && error.status === 422) return "입력한 내용을 다시 확인해 주세요.";
  return "서버에 연결하지 못했어요. 잠시 뒤 다시 시도해 주세요.";
};

/** 비밀번호 찾기. 성공하면 null, 실패하면 보여 줄 문장 */
const password = (action: string) => (body: Record<string, string>) =>
  request("POST", `/account/password/${action}`, body).then(() => null, problem);
export const sendResetCode = password("forgot");
export const resetPassword = password("reset");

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

export function useAccount() {
  const path = "/account";
  const { data, failed, reload } = useResource<Account>(path);

  /** 성공하면 null, 실패하면 보여 줄 문장 */
  const send = (action: string, body?: unknown) =>
    enqueue(async () => {
      try {
        await request("POST", `${path}/${action}`, body);
        const account = await request<Account>("GET", path);
        // 사용자가 바뀌었으니 전 사용자의 화면 데이터를 버린다.
        cache.clear();
        store(path, account);
        return null;
      } catch (error) {
        return problem(error);
      }
    });

  return {
    account: data,
    failed,
    reload,
    login: (body: Record<string, string>) => send("login", body),
    signup: (body: Record<string, string>) => send("signup", body),
    logout: () => send("logout"),
  };
}
