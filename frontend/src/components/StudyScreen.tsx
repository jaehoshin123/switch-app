"use client";

import { Fragment, useEffect, type ReactNode } from "react";
import { useStudy } from "@/data/api";
import { patchWork, useUi, workFor } from "@/data/ui-state";
import { matchWords, sameAsAny } from "@/domain/compare";
import type { Card, Filters, Rating, Study, Track } from "@/domain/types";
import { Favorite, Offline, Screen, Waiting } from "./Screen";
import { MODES, SCOPES, StudySettings } from "./Settings";

const RATINGS: [Rating, string][] = [["again", "못함"], ["hard", "애매함"], ["good", "잘함"]];

export function StudyScreen({ track, title, onExit }: { track: Track; title: string; onExit?: () => void }) {
  const ui = useUi();
  const api = useStudy(track);
  const { study, failed, reload } = api;
  const card = study?.card;
  const work = workFor(ui, track, card?.id ?? "");

  const reveal = () => card && !card.answer && api.reveal(card.id, work.draft);
  const rate = (rating: Rating) => card?.answer && api.rate(card.id, rating, work.usedTarget);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.repeat || e.ctrlKey || e.metaKey || e.altKey || document.querySelector("dialog[open]")) return;
      const target = e.target as HTMLElement;
      if (target.closest("textarea, select")) return;
      if (e.key === " " && target.closest("button, a, input")) return;
      if (e.key === " ") {
        e.preventDefault();
        void reveal();
      }
      const rating = RATINGS[Number(e.key) - 1];
      if (rating) {
        // 다음 문제의 입력 칸에 숫자가 찍히지 않게 한다.
        e.preventDefault();
        void rate(rating[0]);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  if (!study || !ui) return <Waiting title={title} onExit={onExit} failed={failed} onRetry={reload} />;

  const { filters, today } = study;
  const goal = track === "exam" ? today + examLeft(study) : filters.goal;
  const action = !card ? null : card.answer ? (
    <div className="ratings" role="group" aria-label="얼마나 잘 말했나요?">
      {RATINGS.map(([id, label]) => (
        <button key={id} type="button" className={id} onClick={() => rate(id)}>{label}</button>
      ))}
    </div>
  ) : (
    <button type="button" className="primary" onClick={reveal}>정답 확인</button>
  );

  return (
    <Screen title={title} onExit={onExit} action={action}
      settings={<StudySettings study={study} track={track} onChange={api.setFilters} onReset={reload} />}>
      {failed && <Offline onRetry={reload} />}
      <div className="progress-row">
        <span>{track === "exam" ? SCOPES[filters.scope] : MODES[filters.mode]}</span>
        <span aria-label={`오늘 ${today}문제, 전체 ${goal}문제`}><b>{today}</b> / {goal.toLocaleString("ko-KR")}</span>
      </div>
      <progress value={Math.min(today, goal)} max={Math.max(goal, 1)} aria-label="오늘 진행도" />
      {card ? (
        <StudyCard key={card.id} card={card} word={track === "word"}
          favorite={<Favorite on={card.favorite} onToggle={() => api.setFavorite(card.id, !card.favorite)} />}
          usedTarget={work.usedTarget}
          onUsedTarget={(usedTarget) => patchWork(track, card.id, { usedTarget })}
          onHint={() => api.hint(card.id)}
          input={(track === "sentence" || track === "word") && (
            <textarea
              className="draft" lang="en" rows={track === "word" ? 1 : 2} maxLength={300}
              aria-label="영어로 입력(선택)" placeholder={track === "word" ? "영단어를 써 보세요 (선택)" : "영어로 써 보세요 (선택)"}
              autoCapitalize={track === "word" ? "none" : "sentences"} autoComplete="off" autoCorrect="off" spellCheck={false} enterKeyHint="done"
              // 직전 문제를 입력으로 풀었다면 바로 이어서 쓸 수 있게 한다(화면 키보드가 뜨는 기기는 제외).
              autoFocus={study.lastTyped && matchMedia("(pointer: fine)").matches}
              value={work.draft}
              onChange={(e) => patchWork(track, card.id, { draft: e.target.value })}
              onKeyDown={(e) => {
                if (e.key !== "Enter" || e.nativeEvent.isComposing) return;
                e.preventDefault();
                if (!e.repeat) void reveal();
              }}
            />
          )} />
      ) : (
        <Empty study={study} track={track} onChange={api.setFilters} onRestart={api.restart} onExit={onExit} />
      )}
    </Screen>
  );
}

/** 시험에서 지금 풀 수 있는 문제 수 */
const examLeft = ({ filters, freshCount, dueCount }: Study) => (filters.scope === "review" ? 0 : freshCount) + dueCount;

function StudyCard({ card, word, favorite, input, usedTarget, onUsedTarget, onHint }: {
  card: Card;
  word: boolean;
  favorite: ReactNode;
  input: ReactNode;
  usedTarget: boolean;
  onUsedTarget: (on: boolean) => void;
  onHint: () => void;
}) {
  const { answer } = card;
  const answers = answer && (
    <section className="answers" aria-live="polite">
      {answer.target && (
        <>
          <div className="target">
            <b lang="en">{answer.target.verb}</b> {answer.target.meaning}
            <small>{answer.target.form}</small>
          </div>
          <label className="check">
            <input type="checkbox" checked={usedTarget} onChange={(e) => onUsedTarget(e.target.checked)} />
            이 구동사를 써서 말했어요
          </label>
        </>
      )}
      {answer.typed && (
        <>
          <h2>내 답</h2>
          <p className="my-answer" lang="en">{answer.typed}</p>
          <h2>정답</h2>
        </>
      )}
      <ul>
        {answer.answers.map((a) => (
          <li key={a} lang="en">
            {answer.typed
              ? matchWords(a, answer.typed).map((w, i) => <Fragment key={i}>{i > 0 && " "}{w.same ? <mark>{w.word}</mark> : w.word}</Fragment>)
              : a}
          </li>
        ))}
      </ul>
      {answer.typed && (word
        ? <p className="note">{sameAsAny(answer.answers, answer.typed) ? "정답과 같아요." : "정답과 달라요. 철자를 비교해 보세요."}</p>
        : <p className="note"><mark>색칠한 단어</mark>는 내 답에도 있어요.</p>)}
      <p className="note">{word ? "비슷한 뜻의 다른 단어도 있을 수 있어요." : card.image ? "이 밖에도 여러 가지로 표현할 수 있어요." : "뜻이 통하면 다른 표현도 좋아요."}</p>
    </section>
  );

  if (card.image)
    return (
      <div className="image-card">
        <div className="photo">
          <img src={card.image.src} alt={card.image.alt} />
          {favorite}
        </div>
        {answers || <p className="image-prompt">{card.prompt}</p>}
      </div>
    );

  return (
    <div className={`card prompt-card${answer ? " revealed" : ""}`}>
      {favorite}
      <p className="prompt">{card.prompt}</p>
      {answers || input || (
        <div className="hint" aria-live="polite">
          {card.learnedVerbs.length > 0 && (
            <div className="word-bank">
              <span>학습한 구동사</span>
              <ul>{card.learnedVerbs.map((v) => <li key={v} lang="en">{v}</li>)}</ul>
            </div>
          )}
          {card.hint && <b lang="en">{card.hint}</b>}
          {card.hintLevel < 2 && (
            <button type="button" className="text-button" onClick={onHint}>
              {card.hintLevel === 0 ? "첫 글자 보기" : "구동사 보기"}
            </button>
          )}
        </div>
      )}
    </div>
  );
}

function Empty({ study, track, onChange, onRestart, onExit }: {
  study: Study;
  track: Track;
  onChange: (filters: Partial<Filters>) => void;
  onRestart: () => void;
  onExit?: () => void;
}) {
  const { mode, scope } = study.filters;
  const repeatable = track === "exam" ? scope === "favorite" : mode === "random";
  const reviewing = track === "exam" ? scope === "review" : mode === "review";
  let message = "이 조건에서 풀 수 있는 새 문제를 모두 마쳤어요.";
  if (track === "exam" && scope === "learned") message = "지금 볼 시험 문제가 없어요. 구동사를 더 학습하거나 복습할 때가 되면 다시 나와요.";
  else if (reviewing) message = "지금 복습할 문제가 없어요.";
  else if (repeatable) message = study.seenCount ? "이번 세션의 문제를 모두 풀었어요." : "조건에 맞는 문제가 없어요.";

  return (
    <div className="card empty">
      <p>{message}</p>
      {repeatable && study.seenCount > 0 ? (
        <button type="button" className="text-button" onClick={onRestart}>처음부터 다시 풀기</button>
      ) : track === "exam" ? (
        scope === "learned"
          ? <button type="button" className="text-button" onClick={onExit}>학습으로 돌아가기</button>
          : <button type="button" className="text-button" onClick={() => onChange({ scope: "learned" })}>학습한 구동사로 풀기</button>
      ) : (
        mode !== "random" && <button type="button" className="text-button" onClick={() => onChange({ mode: "random" })}>전체 랜덤으로 풀기</button>
      )}
    </div>
  );
}
