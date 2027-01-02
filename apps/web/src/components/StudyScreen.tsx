"use client";

import Link from "next/link";
import { Fragment, useEffect, type ReactNode } from "react";
import { useStudy } from "@/data/api";
import { patchWork, useUi, workFor } from "@/data/ui-state";
import { matchWords, sameAsAny } from "@/domain/compare";
import type { Card, Filters, Study, Track } from "@/domain/types";
import { Icon } from "./icons";
import { Favorite, Offline, Screen, Waiting } from "./Screen";
import { SenseCard } from "./SenseCard";
import { StudySettings } from "./Settings";

const NEW: Record<Track, string> = { word: "새로운 단어", sentence: "새로운 문장", exam: "새로운 구동사", image: "새로운 이미지" };

/** exam이면 구동사 시험. 구동사 탭에서는 학습 카드만 보여 준다. */
export function StudyScreen({ track, title, exam = false }: { track: Track; title: string; exam?: boolean }) {
  const ui = useUi();
  const api = useStudy(track);
  const { study, failed, reload } = api;
  const cards = track === "exam" && !exam;
  const card = cards ? null : study?.card;
  const sense = cards ? study?.sense : null;
  const hasPrevious = cards ? study?.hasPreviousSense : study?.hasPrevious;
  const back = exam ? "/phrasal-verbs" : undefined;
  const work = workFor(ui, track, card?.id ?? "");

  const reveal = () => card && !card.answer && api.reveal(card.id, work.draft);
  const next = () => (sense ? api.learned(sense.id) : card?.answer && api.next(card.id));
  const again = () => {
    if (!card?.answer || card.past) return;
    // 답을 처음부터 다시 쓰게 입력 칸을 비운다.
    patchWork(track, card.id, { draft: "" });
    void api.retry(card.id);
  };
  const previous = () => hasPrevious && (cards ? api.previousSense() : api.previous());

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.repeat || e.ctrlKey || e.metaKey || e.altKey || document.querySelector("dialog[open]")) return;
      const target = e.target as HTMLElement;
      if (target.closest("textarea, select, input:not([type=checkbox])")) return;
      if (e.key === " " && target.closest("button, a, input")) return;
      if (e.key === " ") {
        e.preventDefault();
        void reveal();
      }
      if (e.key === "ArrowRight") void next();
      if (e.key === "ArrowLeft") void previous();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  if (!study || !ui) return <Waiting title={title} back={back} failed={failed} onRetry={reload} />;

  const today = exam ? study.exam!.done : study.today;
  const target = exam ? study.exam!.total : study.target;
  const seen = sense ? sense.learned : card?.seen;
  const canRetry = card?.answer && !card.past;
  const action = (card || sense || hasPrevious) && (
    <div className={`step-actions${canRetry ? " with-again" : ""}`}>
      <button type="button" className="secondary" disabled={!hasPrevious} onClick={previous}>이전</button>
      {canRetry && <button type="button" className="secondary" onClick={again}>다시</button>}
      {sense && <button type="button" className="primary" onClick={next}>다음</button>}
      {card && (card.answer
        ? <button type="button" className="primary" onClick={next}>다음</button>
        : <button type="button" className="primary" onClick={reveal}>정답 확인</button>)}
    </div>
  );

  return (
    <Screen title={title} action={action} back={back} backLabel={exam ? "나가기" : undefined}
      settings={!exam && <StudySettings study={study} track={track} onChange={api.setFilters} onShowSense={api.showSense} onReset={reload} />}>
      {failed && <Offline onRetry={reload} />}
      <div className="progress-row">
        <span>{exam ? title : (sense || card) && (seen ? "복습" : NEW[track])}</span>
        <span aria-label={exam ? `${target}문제 중 ${today}문제 풂` : `오늘 ${today}문제, 목표 ${target}문제`}><b>{today}</b> / {target.toLocaleString("ko-KR")}</span>
      </div>
      <progress value={target ? Math.min(today, target) : 1} max={target || 1} aria-label={exam ? "시험 진행도" : "오늘 진행도"} />
      {sense ? (
        <SenseCard sense={sense} onFavorite={() => api.setSenseFavorite(sense.id, !sense.favorite)} />
      ) : card ? (
        <StudyCard key={card.id} card={card} word={track === "word"}
          favorite={<Favorite on={card.favorite} onToggle={() => api.setFavorite(card.id, !card.favorite)} />}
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
      ) : exam ? (
        <ExamEnd done={today} />
      ) : (
        <Empty study={study} track={track} onChange={api.setFilters} onRestart={api.restart} />
      )}
      {cards && <ExamLink exam={study.exam!} />}
      {exam && card && <p className="note exam-note">나가도 여기까지 저장돼서 이어서 볼 수 있어요.</p>}
    </Screen>
  );
}

/** 학습한 구동사 시험으로 가는 버튼 */
function ExamLink({ exam: { done, total } }: { exam: NonNullable<Study["exam"]> }) {
  if (!total) return <p className="secondary link-button exam-link" aria-disabled>구동사 시험<small>학습한 뒤에 볼 수 있어요</small></p>;
  const [label, href] = done === total ? ["시험 결과 보기", "/today/exam"] : [done ? "시험 이어서 보기" : "구동사 시험 보기", "/phrasal-verbs/exam"];
  return (
    <Link href={href} className="secondary link-button exam-link">
      {label}<span>{done ? `${done} / ${total}` : `${total}문제`}<Icon name="next" /></span>
    </Link>
  );
}

const ExamEnd = ({ done }: { done: number }) => (
  <div className="card empty">
    <p>{done ? "학습한 구동사 시험을 모두 봤어요." : "아직 시험 볼 구동사가 없어요."}</p>
    <Link href={done ? "/today/exam" : "/phrasal-verbs"} className="text-button link-button">{done ? "결과 보기" : "구동사 학습하기"}</Link>
  </div>
);

function StudyCard({ card, word, favorite, input, onHint }: {
  card: Card;
  word: boolean;
  favorite: ReactNode;
  input: ReactNode;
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
        {answer.answers.map((a, n) => (
          <li key={a}>
            {answer.target && <h2>{answer.target.used[n] ? "구동사를 활용한 문장" : "구동사를 쓰지 않은 문장"}</h2>}
            <p className="answer" lang="en">
              {answer.typed
                ? matchWords(a, answer.typed).map((w, i) => <Fragment key={i}>{i > 0 && " "}{w.same ? <mark>{w.word}</mark> : w.word}</Fragment>)
                : a}
            </p>
          </li>
        ))}
      </ul>
      {answer.typed && (word
        ? <p className="note">{sameAsAny(answer.answers, answer.typed) ? "정답과 같아요." : "정답과 달라요. 철자를 비교해 보세요."}</p>
        : <p className="note"><mark>색칠한 단어</mark>는 내 답에도 있어요.</p>)}
      {card.image && <p className="note">이 밖에도 여러 가지로 표현할 수 있어요.</p>}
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

function Empty({ study, track, onChange, onRestart }: {
  study: Study;
  track: Track;
  onChange: (filters: Partial<Filters>) => void;
  onRestart: () => void;
}) {
  const { mode, scope } = study.filters;
  const repeatable = track === "exam" ? scope === "favorite" || scope === "all" : mode === "random";
  const reviewing = track === "exam" ? scope === "review" : mode === "review";
  const guided = track === "exam" ? scope === "learned" : mode === "auto";
  let message = "이 조건에서 풀 수 있는 새 문제를 모두 마쳤어요.";
  if (guided && track === "exam") message = "지금 볼 구동사를 모두 봤어요.";
  else if (guided) message = "조건에 맞는 문제가 없어요. 필터를 바꿔 보세요.";
  else if (reviewing) message = "지금 복습할 문제가 없어요.";
  else if (repeatable) message = study.seenCount ? "이번 세션의 문제를 모두 풀었어요." : "조건에 맞는 문제가 없어요.";

  return (
    <div className="card empty">
      <p>{message}</p>
      {repeatable && study.seenCount > 0 ? (
        <button type="button" className="text-button" onClick={onRestart}>처음부터 다시 풀기</button>
      ) : (
        !guided && <button type="button" className="text-button" onClick={() => onChange(track === "exam" ? { scope: "learned" } : { mode: "auto" })}>이어서 학습하기</button>
      )}
    </div>
  );
}
