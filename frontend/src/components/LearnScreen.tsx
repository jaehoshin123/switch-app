"use client";

import { useEffect, type ReactNode } from "react";
import { useSenses } from "@/data/api";
import { updateUi, useUi } from "@/data/ui-state";
import { filterSenses, neighbor } from "@/domain/senses";
import { Icon } from "./icons";
import { Favorite, Offline, Screen, Waiting } from "./Screen";
import { LearnSettings } from "./Settings";

const show = (senseId: string) => updateUi((s) => ({ ...s, learn: { ...s.learn, senseId } }));

export function LearnScreen({ tabs }: { tabs: ReactNode }) {
  const ui = useUi();
  const { senses, failed, reload, complete, setFavorite } = useSenses();
  const list = senses && ui ? filterSenses(senses, ui.learn.filter, ui.learn.query) : [];
  const sense = list.find((x) => x.id === ui?.learn.senseId) ?? list[0];

  useEffect(() => {
    if (!sense) return;
    const onKey = (e: KeyboardEvent) => {
      if (document.querySelector("dialog[open]")) return;
      if (e.key === "ArrowRight") show(neighbor(list, sense.id, 1).id);
      if (e.key === "ArrowLeft") show(neighbor(list, sense.id, -1).id);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  if (!senses || !ui) return <Waiting title="구동사" tabs={tabs} failed={failed} onRetry={reload} />;

  const settings = <LearnSettings total={senses.length} list={list} learn={ui.learn} onReset={reload} />;
  if (!sense)
    return (
      <Screen title="구동사" tabs={tabs} settings={settings} action={null}>
        {failed && <Offline onRetry={reload} />}
        <div className="card empty">
          <p>조건에 맞는 구동사가 없어요.</p>
          <button type="button" className="text-button" onClick={() => updateUi((s) => ({ ...s, learn: { ...s.learn, filter: "all", query: "" } }))}>
            전체 보기
          </button>
        </div>
      </Screen>
    );

  const next = neighbor(list, sense.id, 1).id;
  const learned = senses.filter((x) => x.learned).length;
  return (
    <Screen title="구동사" tabs={tabs} settings={settings}
      action={
        <div className="learn-actions">
          <button type="button" className="step" aria-label="이전 구동사" onClick={() => show(neighbor(list, sense.id, -1).id)}><Icon name="prev" /></button>
          <button type="button" className="primary" onClick={() => { if (!sense.learned) void complete(sense.id); show(next); }}>
            {sense.learned ? "다음 구동사" : "학습 완료"}
          </button>
          <button type="button" className="step" aria-label="다음 구동사" onClick={() => show(next)}><Icon name="next" /></button>
        </div>
      }>
      {failed && <Offline onRetry={reload} />}
      <div className="progress-row">
        <span>학습 완료</span>
        <span aria-label={`${senses.length}개 중 ${learned}개 학습 완료`}><b>{learned}</b> / {senses.length}</span>
      </div>
      <progress value={learned} max={senses.length} aria-label="구동사 학습 진행도" />
      <article className="card learn-card">
        <span className="position">{list.indexOf(sense) + 1}번째{sense.learned && " · 학습함"}</span>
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
