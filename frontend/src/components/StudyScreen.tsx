"use client";

import { Fragment, useEffect, useState, type ReactNode } from "react";
import { cards, senses } from "@/content";
import { matchWords } from "@/domain/compare";
import { patchSession, pickNext, rate, todayCount, toggle, withNext } from "@/domain/engine";
import type { Card, Rating, Session, StudyState, Track } from "@/domain/types";
import { update, useStudy } from "@/store/study-store";
import { Favorite, Screen } from "./Screen";
import { MODES, SCOPES, StudySettings } from "./Settings";

const RATINGS: [Rating, string][] = [["again", "못함"], ["hard", "애매함"], ["good", "잘함"]];

/** 지금 문제가 없을 때만 새로 고른다. 없으면 상태를 그대로 둔다. */
const ensureCard = (track: Track) =>
  update((s) => {
    if (cards.some((c) => c.id === s.sessions[track].currentId)) return s;
    return pickNext(s, track, cards, Date.now()) ? withNext(s, track, cards, Date.now()) : s;
  });

export function StudyScreen({ track, title, tabs }: { track: Track; title: string; tabs?: ReactNode }) {
  const state = useStudy();
  const [now, setNow] = useState(0);

  // 날짜가 바뀌거나 복습 시간이 되면 화면에 반영한다.
  useEffect(() => {
    const tick = () => { setNow(Date.now()); ensureCard(track); };
    tick();
    const timer = setInterval(tick, 30_000);
    return () => clearInterval(timer);
  }, [track]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.repeat || e.ctrlKey || e.metaKey || e.altKey || document.querySelector("dialog[open]")) return;
      const target = e.target as HTMLElement;
      if (target.closest("textarea, select")) return;
      if (e.key === " " && target.closest("button, a, input")) return;
      if (e.key === " ") {
        e.preventDefault();
        update((s) => (s.sessions[track].currentId ? patchSession(s, track, { revealed: true }) : s));
      }
      const rating = RATINGS[Number(e.key) - 1];
      if (rating) {
        // 다음 문제의 입력 칸에 숫자가 찍히지 않게 한다.
        e.preventDefault();
        update((s) => rate(s, track, rating[0], cards, Date.now()));
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [track]);

  if (!state || !now) return <Screen title={title} tabs={tabs} settings={null} action={null}><div className="card" aria-busy="true" /></Screen>;

  const session = state.sessions[track];
  const card = cards.find((c) => c.id === session.currentId);
  const patch = (p: Partial<Session>) => update((s) => patchSession(s, track, p));
  const count = todayCount(state, track, now);
  const goal = state.goals[track];

  const action = !card ? null : session.revealed ? (
    <div className="ratings" role="group" aria-label="얼마나 잘 말했나요?">
      {RATINGS.map(([id, label]) => (
        <button key={id} type="button" className={id} onClick={() => update((s) => rate(s, track, id, cards, Date.now()))}>{label}</button>
      ))}
    </div>
  ) : (
    <button type="button" className="primary" onClick={() => patch({ revealed: true })}>정답 확인</button>
  );

  return (
    <Screen title={title} tabs={tabs} action={action} settings={<StudySettings state={state} track={track} now={now} />}>
      <div className="progress-row">
        <span>{track === "exam" ? SCOPES[session.scope] : MODES[session.mode]}</span>
        <span aria-label={`오늘 ${count}문제, 목표 ${goal}문제`}><b>{count}</b> / {goal.toLocaleString("ko-KR")}</span>
      </div>
      <progress value={Math.min(count, goal)} max={goal} aria-label="오늘 진행도" />
      {card ? <StudyCard key={card.id} card={card} state={state} session={session} patch={patch} /> : <Empty state={state} track={track} />}
    </Screen>
  );
}

function StudyCard({ card, state, session, patch }: {
  card: Card;
  state: StudyState;
  session: Session;
  patch: (p: Partial<Session>) => void;
}) {
  const sense = senses.find((x) => x.id === card.senseId);
  const favorite = (
    <Favorite on={state.favorites.includes(card.id)} onToggle={() => update((s) => ({ ...s, favorites: toggle(s.favorites, card.id) }))} />
  );
  const typed = session.draft.trim();
  const answers = session.revealed && (
    <section className="answers" aria-live="polite">
      {sense && (
        <div className="target">
          <b>{sense.verb}</b> {sense.meaning}
          <small>{card.form}</small>
        </div>
      )}
      {sense && (
        <label className="check">
          <input type="checkbox" checked={session.usedTarget} onChange={(e) => patch({ usedTarget: e.target.checked })} />
          이 구동사를 써서 말했어요
        </label>
      )}
      {typed && (
        <>
          <h2>내 답</h2>
          <p className="my-answer" lang="en">{typed}</p>
          <h2>정답</h2>
        </>
      )}
      <ul>
        {card.answers.map((a) => (
          <li key={a} lang="en">
            {typed ? matchWords(a, typed).map((w, i) => <Fragment key={i}>{i > 0 && " "}{w.same ? <mark>{w.word}</mark> : w.word}</Fragment>) : a}
          </li>
        ))}
      </ul>
      {typed && <p className="note"><mark>색칠한 단어</mark>는 내 답에도 있어요.</p>}
      <p className="note">{card.image ? "이 밖에도 여러 가지로 표현할 수 있어요." : "뜻이 통하면 다른 표현도 좋아요."}</p>
    </section>
  );

  if (card.image)
    return (
      <div className="image-card">
        <div className="photo">
          <img src={`${process.env.NEXT_PUBLIC_BASE_PATH ?? ""}${card.image.src}`} alt={card.image.alt} />
          {favorite}
        </div>
        {answers || <p className="image-prompt">{card.prompt}</p>}
      </div>
    );

  return (
    <div className={`card prompt-card${session.revealed ? " revealed" : ""}`}>
      {favorite}
      <p className="prompt">{card.prompt}</p>
      {answers}
      {card.track === "sentence" && !session.revealed && (
        <textarea
          className="draft" lang="en" rows={2} maxLength={300}
          aria-label="영어로 입력(선택)" placeholder="영어로 써 보세요 (선택)"
          autoCapitalize="sentences" autoComplete="off" autoCorrect="off" spellCheck={false} enterKeyHint="done"
          // 직전 문제를 입력으로 풀었다면 바로 이어서 쓸 수 있게 한다(화면 키보드가 뜨는 기기는 제외).
          autoFocus={!!state.attempts.findLast((a) => a.track === "sentence")?.typed && matchMedia("(pointer: fine)").matches}
          value={session.draft}
          onChange={(e) => patch({ draft: e.target.value })}
          onKeyDown={(e) => {
            if (e.key !== "Enter" || e.nativeEvent.isComposing) return;
            e.preventDefault();
            patch({ revealed: true });
          }}
        />
      )}
      {sense && !session.revealed && (
        <div className="hint" aria-live="polite">
          {session.hint > 0 && <b lang="en">{session.hint === 1 ? `${sense.verb[0]}…` : sense.verb}</b>}
          {session.hint < 2 && (
            <button type="button" className="text-button" onClick={() => patch({ hint: session.hint === 0 ? 1 : 2 })}>
              {session.hint === 0 ? "첫 글자 힌트" : "구동사 보기"}
            </button>
          )}
        </div>
      )}
    </div>
  );
}

function Empty({ state, track }: { state: StudyState; track: Track }) {
  const { mode, scope, seen } = state.sessions[track];
  const repeatable = track === "exam" ? scope === "favorite" : mode === "random";
  const reviewing = track === "exam" ? scope === "review" : mode === "review";
  const go = (p: Partial<Session>) =>
    update((s) => withNext(patchSession(s, track, { ...p, seen: [] }), track, cards, Date.now()));
  let message = "이 조건에서 풀 수 있는 새 문제를 모두 마쳤어요.";
  if (reviewing) message = "지금 복습할 문제가 없어요.";
  else if (repeatable) message = seen.length ? "이번 세션의 문제를 모두 풀었어요." : "조건에 맞는 문제가 없어요.";

  return (
    <div className="card empty">
      <p>{message}</p>
      {repeatable && seen.length > 0 ? (
        <button type="button" className="text-button" onClick={() => go({})}>처음부터 다시 풀기</button>
      ) : track === "exam" ? (
        scope !== "all" && <button type="button" className="text-button" onClick={() => go({ scope: "all" })}>전체 구동사로 풀기</button>
      ) : (
        mode !== "random" && <button type="button" className="text-button" onClick={() => go({ mode: "random" })}>전체 랜덤으로 풀기</button>
      )}
    </div>
  );
}
