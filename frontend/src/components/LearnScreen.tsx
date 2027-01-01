"use client";

import { useEffect } from "react";
import { useSenses } from "@/data/api";
import { updateUi, useUi } from "@/data/ui-state";
import { filterSenses, neighbor, nextToLearn, setOf } from "@/domain/senses";
import { useExamOpen, useStartExam } from "./ExamLayer";
import { Icon } from "./icons";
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
  // 학습을 마쳐 필터에서 빠진 것도 다음으로 넘기기 전까지는 그대로 보여 준다.
  const sense = senses?.find((x) => x.id === ui?.learn.senseId) ?? list[0];
  const examOpen = useExamOpen();
  const startExam = useStartExam();
  const move = (step: 1 | -1) => sense && list.length > 0 && show(neighbor(list, sense.id, step).id);

  useEffect(() => {
    if (!sense) return;
    const onKey = (e: KeyboardEvent) => {
      if (examOpen || document.querySelector("dialog[open]")) return;
      if (e.key === "ArrowRight") move(1);
      if (e.key === "ArrowLeft") move(-1);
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
  const learned = set.filter((x) => x.learned).length;
  const ready = learned === set.length;
  const next = nextToLearn(set, sense.id);
  const finish = () => {
    if (!sense.learned) void complete(sense.id);
    if (next) show(next.id);
  };
  return (
    <Screen title="구동사" settings={settings}
      action={
        <div className="learn-actions">
          <button type="button" className="step" aria-label="이전 구동사" onClick={() => move(-1)}><Icon name="prev" /></button>
          <button type="button" className="primary" onClick={ready ? startExam : finish}>
            {ready ? "활용 시험 보기" : sense.learned ? "이어서 학습" : "학습 완료"}
          </button>
          <button type="button" className="step" aria-label="다음 구동사" onClick={() => move(1)}><Icon name="next" /></button>
        </div>
      }>
      {failed && <Offline onRetry={reload} />}
      <div className="progress-row">
        <span aria-live="polite">{ready ? "이제 활용 시험을 볼 수 있어요" : `${set.length}개를 마치면 활용 시험`}</span>
        <span aria-label={`${set.length}개 중 ${learned}개 학습 완료`}><b>{learned}</b> / {set.length}</span>
      </div>
      <progress value={learned} max={set.length} aria-label="구동사 학습 진행도" />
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
