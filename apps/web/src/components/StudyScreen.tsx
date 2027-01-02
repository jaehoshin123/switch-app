"use client";

import Link from "next/link";
import { Fragment, useEffect, useRef, useState, type ReactNode } from "react";
import { useStudy } from "@/data/api";
import { patchWork, useUi, workFor } from "@/data/ui-state";
import { matchWords } from "@/domain/compare";
import type { Card, Filters, Study, Track } from "@/domain/types";
import { Icon } from "./icons";
import { Favorite, Offline, Screen, SeenTag, Waiting } from "./Screen";
import { SenseCard } from "./SenseCard";
import { StudySettings } from "./Settings";

const TODAY: Record<Track, string> = { word: "오늘의 단어", sentence: "오늘의 문장", exam: "오늘의 구동사", image: "오늘의 이미지" };
const NEW: Record<Track, string> = { word: "새로운 단어", sentence: "새로운 문장", exam: "새로운 구동사", image: "새로운 이미지" };

/** onClose가 있으면 겹쳐 뜬 창에서 보는 구동사 시험이다. 구동사 탭에서는 학습 카드만 보여 준다. */
export function StudyScreen({ track, title, onClose }: { track: Track; title: string; onClose?: () => void }) {
  const exam = onClose !== undefined;
  const [examOpen, setExamOpen] = useState(false);
  const [checking, setChecking] = useState(false);
  const ui = useUi();
  const api = useStudy(track);
  const { study, failed, reload } = api;
  const cards = track === "exam" && !exam;
  const card = cards ? null : study?.card;
  const sense = cards ? study?.sense : null;
  const hasPrevious = cards ? study?.hasPreviousSense : study?.hasPrevious;
  const work = workFor(ui, track, card?.id ?? "");

  const reveal = async () => {
    if (!card || card.answer || checking) return;
    setChecking(true);
    await api.reveal(card.id, work.draft);
    setChecking(false);
  };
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
      if (e.repeat || e.ctrlKey || e.metaKey || e.altKey || (!exam && document.querySelector("dialog[open]"))) return;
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

  if (!study || !ui) return <Waiting title={title} onClose={onClose} failed={failed} onRetry={reload} />;

  const today = exam ? study.exam!.done : study.today;
  const target = exam ? study.exam!.total : study.target;
  const canRetry = card?.answer && !card.past;
  const action = (card || sense || hasPrevious) && (
    <div className={`step-actions${canRetry ? " with-again" : ""}`}>
      <button type="button" className="secondary" disabled={!hasPrevious} onClick={previous}>이전</button>
      {canRetry && <button type="button" className="secondary" onClick={again}>다시</button>}
      {sense && <button type="button" className="primary" onClick={next}>다음</button>}
      {card && (card.answer
        ? <button type="button" className="primary" onClick={next}>다음</button>
        : <button type="button" className="primary" disabled={checking} onClick={reveal}>{checking ? "채점하고 있어요" : "정답 확인"}</button>)}
    </div>
  );

  return (
    <Screen title={title} action={action} onClose={onClose}
      settings={!exam && <StudySettings study={study} track={track} onChange={api.setFilters} onShowSense={api.showSense} onReset={reload} />}>
      {failed && <Offline onRetry={reload} />}
      <div className="progress-row">
        <span>{exam ? "학습한 구동사로 말해 보기" : TODAY[track]}</span>
        <span aria-label={exam ? `${target}문제 중 ${today}문제 풂` : `오늘 ${today}문제, 목표 ${target}문제`}><b>{today}</b> / {target.toLocaleString("ko-KR")}</span>
      </div>
      <progress value={target ? Math.min(today, target) : 1} max={target || 1} aria-label={exam ? "시험 진행도" : "오늘 진행도"} />
      {sense ? (
        <SenseCard sense={sense} tag={<SeenTag seen={sense.learned} fresh={NEW[track]} />} onFavorite={() => api.setSenseFavorite(sense.id, !sense.favorite)} />
      ) : card ? (
        <StudyCard key={card.id} card={card}
          tag={!exam && <SeenTag seen={card.seen} fresh={NEW[track]} />}
          favorite={<Favorite on={card.favorite} onToggle={() => api.setFavorite(card.id, !card.favorite)} />}
          onHint={() => api.hint(card.id)}
          input={(
            <textarea
              className="draft" lang="en" rows={track === "word" ? 1 : 2} maxLength={300}
              aria-label="영어로 입력" readOnly={checking} placeholder={track === "word" ? "단어를 입력해주세요" : "문장을 입력해주세요"}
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
        <ExamEnd done={today} onClose={onClose!} />
      ) : (
        <Empty study={study} track={track} onChange={api.setFilters} onRestart={api.restart} />
      )}
      {cards && <ExamLink exam={study.exam!} onOpen={() => setExamOpen(true)} />}
      {examOpen && <ExamWindow onClose={() => setExamOpen(false)} />}
      {exam && card && <p className="note exam-note">나가도 여기까지 저장돼서 이어서 볼 수 있어요.</p>}
    </Screen>
  );
}

/** 구동사 화면 위에 겹쳐 뜨는 시험 창 */
function ExamWindow({ onClose }: { onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    if (!dialog.current?.open) dialog.current?.showModal();
  }, []);
  return (
    <dialog ref={dialog} className="sheet exam-window" aria-label="구동사 시험" onClose={onClose}>
      <StudyScreen track="exam" title="구동사 시험" onClose={() => dialog.current?.close()} />
    </dialog>
  );
}

/** 학습한 구동사 시험을 여는 버튼 */
function ExamLink({ exam: { done, total }, onOpen }: { exam: NonNullable<Study["exam"]>; onOpen: () => void }) {
  if (!total) return <p className="secondary link-button exam-link" aria-disabled>구동사 시험<small>학습한 뒤에 볼 수 있어요</small></p>;
  const amount = <span>{done ? `${done} / ${total}` : `${total}문제`}<Icon name="next" /></span>;
  if (done === total) return <Link href="/today/exam" className="secondary link-button exam-link">시험 결과 보기{amount}</Link>;
  return (
    <button type="button" className="secondary link-button exam-link" onClick={onOpen}>
      {done ? "시험 이어서 보기" : "구동사 시험 보기"}{amount}
    </button>
  );
}

const ExamEnd = ({ done, onClose }: { done: number; onClose: () => void }) => (
  <div className="card empty">
    <p>{done ? "학습한 구동사 시험을 모두 봤어요." : "아직 시험 볼 구동사가 없어요."}</p>
    {done
      ? <Link href="/today/exam" className="text-button link-button">결과 보기</Link>
      : <button type="button" className="text-button" onClick={onClose}>구동사 학습하기</button>}
  </div>
);

function StudyCard({ card, tag, favorite, input, onHint }: {
  card: Card;
  tag: ReactNode;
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
        </>
      )}
      <Verdict answer={answer} past={card.past} />
      {(answer.typed || answer.correct !== null) && <h2>정답</h2>}
      <ul>
        {answer.answers.map((a, n) => (
          <li key={a}>
            {answer.target && <h2>{answer.target.used[n] ? "구동사를 활용한 문장" : "구동사를 쓰지 않은 문장"}</h2>}
            <p className="answer" lang="en">
              {a}
            </p>
          </li>
        ))}
      </ul>
      {card.image && <p className="note">이 밖에도 여러 가지로 표현할 수 있어요.</p>}
    </section>
  );

  if (card.image)
    return (
      <div className="image-card">
        <div className="photo">
          <img src={card.image.src} alt={card.image.alt} />
          {tag}
          {favorite}
        </div>
        {answers || <><p className="image-prompt">{card.prompt}</p>{input}</>}
      </div>
    );

  return (
    <div className={`card prompt-card${answer ? " revealed" : ""}`}>
      {tag}
      {favorite}
      <p className="prompt">{card.prompt}</p>
      {!answer && card.learnedVerbs.length > 0 && (
        <div className="hint" aria-live="polite">
          <div className="word-bank">
            <span>학습한 구동사</span>
            <ul>{card.learnedVerbs.map((v) => <li key={v} lang="en">{v}</li>)}</ul>
          </div>
          {card.hint && <b lang="en">{card.hint}</b>}
          {card.hintLevel < 2 && (
            <button type="button" className="text-button" onClick={onHint}>
              {card.hintLevel === 0 ? "첫 글자 보기" : "구동사 보기"}
            </button>
          )}
        </div>
      )}
      {answers || input}
    </div>
  );
}

/** 맞고 틀림과 고칠 점 */
function Verdict({ answer: { typed, correct, corrected, note }, past }: { answer: NonNullable<Card["answer"]>; past: boolean }) {
  if (correct === null) return !past && <p className="verdict">지금은 채점하지 못했어요. 정답과 비교해 보세요.</p>;
  return (
    <div className={`verdict ${correct ? "right" : "wrong"}`}>
      <b>{correct ? "맞았어요" : "틀렸어요"}</b>
      {corrected && (
        <p className="corrected" lang="en">
          {matchWords(corrected, typed ?? "").map((w, i) => <Fragment key={i}>{i > 0 && " "}{w.same ? w.word : <mark>{w.word}</mark>}</Fragment>)}
        </p>
      )}
      {note && <p>{note}</p>}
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
