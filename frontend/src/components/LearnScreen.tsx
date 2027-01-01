"use client";

import { useEffect } from "react";
import { useSenses } from "@/data/api";
import { updateUi, useUi } from "@/data/ui-state";
import { filterSenses, neighbor, setOf } from "@/domain/senses";
import { useExamOpen, useStartExam } from "./ExamLayer";
import { Favorite, Offline, Screen, Waiting } from "./Screen";
import { LearnSettings } from "./Settings";

const show = (senseId: string) => updateUi((s) => ({ ...s, learn: { ...s.learn, senseId } }));

/** 시험이 위에 열려 있는 동안에는 눌리지도 읽히지도 않게 한다. */
export function LearnScreen() {
  return <div className="under" inert={useExamOpen()}><Learn /></div>;
}

function Learn() {
  const ui = useUi();
  const { senses, failed, reload, complete, setFavorite } = useSenses();
  const list = senses && ui ? filterSenses(senses, ui.learn.filter, ui.learn.query) : [];
  // 학습한 뒤 필터에서 빠진 것도 다른 것으로 넘기기 전까지는 그대로 보여 준다.
  const sense = senses?.find((x) => x.id === ui?.learn.senseId) ?? list[0];
  const examOpen = useExamOpen();
  const startExam = useStartExam();
  const atStart = !sense || list.findIndex((x) => x.id === sense.id) <= 0;

  const learn = () => sense && !sense.learned && void complete(sense.id);
  const previous = () => !atStart && show(neighbor(list, sense.id, -1).id);
  /** 다음으로 넘기면 지금 것은 학습한 것으로 기록한다. */
  const next = () => {
    if (!sense) return;
    learn();
    if (list.length) show(neighbor(list, sense.id, 1).id);
  };

  useEffect(() => {
    if (!sense) return;
    const onKey = (e: KeyboardEvent) => {
      if (examOpen || document.querySelector("dialog[open]")) return;
      if (e.key === "ArrowRight" && !e.repeat) next();
      if (e.key === "ArrowLeft") previous();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  if (!senses || !ui) return <Waiting title="구동사" failed={failed} onRetry={reload} />;

  const settings = <LearnSettings total={senses.length} list={list} learn={ui.learn} onReset={reload} />;
  if (!sense)
    return (
      <Screen title="구동사" settings={settings} action={null}>
        {failed && <Offline onRetry={reload} />}
        <div className="card empty">
          <p>조건에 맞는 구동사가 없어요.</p>
          <button type="button" className="text-button" onClick={() => updateUi((s) => ({ ...s, learn: { ...s.learn, filter: "all", query: "" } }))}>
            전체 보기
          </button>
        </div>
      </Screen>
    );

  const set = setOf(senses, sense.id);
  // 지금 보고 있는 것까지 센다. 묶음의 마지막 것을 펼치면 시험 버튼이 나타난다.
  const seen = set.filter((x) => x.learned || x === sense).length;
  return (
    <Screen title="구동사" settings={settings}
      action={
        <div className="learn-actions">
          <button type="button" className="secondary" disabled={atStart} onClick={previous}>이전</button>
          <button type="button" className="primary" onClick={next}>다음</button>
        </div>
      }>
      {failed && <Offline onRetry={reload} />}
      {seen === set.length ? (
        <div className="exam-ready" aria-live="polite">
          <span>{set.length}개를 모두 봤어요</span>
          <button type="button" onClick={() => { learn(); startExam(); }}>활용 시험 보기</button>
        </div>
      ) : (
        <div className="set-progress">
          <div className="progress-row">
            <span>{set.length}개를 보면 활용 시험</span>
            <span aria-label={`${set.length}개 중 ${seen}번째`}><b>{seen}</b> / {set.length}</span>
          </div>
          <progress value={seen} max={set.length} aria-label="묶음 진행도" />
        </div>
      )}
      <article className="card learn-card">
        <span className="position">{senses.indexOf(sense) + 1}번째{sense.learned && " · 학습함"}</span>
        <Favorite on={sense.favorite} onToggle={() => setFavorite(sense.id, !sense.favorite)} />
        <div className="verb">
          <h2 lang="en">{sense.verb}</h2>
          <p className="meaning">{sense.meaning}</p>
          <p className="note">{sense.usage}</p>
        </div>
        <ul className="examples">
          {sense.examples.map((x) => (
            <li key={x.en}><b lang="en">{x.en}</b><span>{x.ko}</span></li>
          ))}
        </ul>
        <p className="note">{sense.separable ? "목적어를 가운데 넣을 수 있어요." : "떼지 않고 붙여서 써요."}</p>
      </article>
    </Screen>
  );
}
