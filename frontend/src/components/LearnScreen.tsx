"use client";

import { useEffect, type ReactNode } from "react";
import { senses } from "@/content";
import { completeSense, filteredSenses, toggle } from "@/domain/engine";
import type { StudyState } from "@/domain/types";
import { update, useStudy } from "@/store/study-store";
import { Icon } from "./icons";
import { Favorite, Screen } from "./Screen";
import { LearnSettings } from "./Settings";

const current = (s: StudyState) => {
  const list = filteredSenses(s, senses);
  return { list, sense: list.find((x) => x.id === s.learn.senseId) ?? list[0] };
};

const move = (step: 1 | -1) =>
  update((s) => {
    const { list, sense } = current(s);
    if (!sense) return s;
    const next = list[(list.indexOf(sense) + step + list.length) % list.length];
    return { ...s, learn: { ...s.learn, senseId: next.id } };
  });

export function LearnScreen({ tabs }: { tabs: ReactNode }) {
  const state = useStudy();

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (document.querySelector("dialog[open]")) return;
      if (e.key === "ArrowRight") move(1);
      if (e.key === "ArrowLeft") move(-1);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  if (!state) return <Screen title="구동사" tabs={tabs} settings={null} action={null}><div className="card" aria-busy="true" /></Screen>;

  const { list, sense } = current(state);
  const settings = <LearnSettings state={state} />;
  if (!sense)
    return (
      <Screen title="구동사" tabs={tabs} settings={settings} action={null}>
        <div className="card empty">
          <p>조건에 맞는 구동사가 없어요.</p>
          <button type="button" className="text-button" onClick={() => update((s) => ({ ...s, learn: { ...s.learn, filter: "all", query: "" } }))}>
            전체 보기
          </button>
        </div>
      </Screen>
    );

  const learned = !!state.senses[sense.id]?.learnedAt;
  return (
    <Screen title="구동사" tabs={tabs} settings={settings}
      action={
        <button type="button" className="primary"
          onClick={() => (learned ? move(1) : update((s) => completeSense(s, sense.id, senses, Date.now())))}>
          {learned ? "다음 구동사" : "학습 완료"}
        </button>
      }>
      <article className="card learn-card">
        <span className="position">{list.indexOf(sense) + 1} / {list.length}{learned && " · 완료"}</span>
        <Favorite on={state.senseFavorites.includes(sense.id)}
          onToggle={() => update((s) => ({ ...s, senseFavorites: toggle(s.senseFavorites, sense.id) }))} />
        <div className="verb-row">
          <button type="button" className="icon-button" aria-label="이전 구동사" onClick={() => move(-1)}><Icon name="prev" /></button>
          <h2 lang="en" className={sense.verb.length > 9 ? "long" : undefined}>{sense.verb}</h2>
          <button type="button" className="icon-button" aria-label="다음 구동사" onClick={() => move(1)}><Icon name="next" /></button>
        </div>
        <p className="meaning">{sense.meaning}</p>
        <ul className="examples">
          {sense.examples.map((x) => (
            <li key={x.en}><b lang="en">{x.en}</b><span>{x.ko}</span></li>
          ))}
        </ul>
        <p className="note">{sense.usage}. {sense.separable ? "목적어를 가운데 넣을 수 있어요." : "붙여서 써요."}</p>
      </article>
    </Screen>
  );
}
