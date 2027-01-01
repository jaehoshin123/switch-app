"use client";

import { useState } from "react";
import { cards, senses } from "@/content";
import { ALL, filteredCards, filteredSenses, initialState, isDue, patchSession, withNext } from "@/domain/engine";
import type { ExamScope, LearnFilter, Mode, Session, StudyState, Track } from "@/domain/types";
import { update } from "@/store/study-store";

export const MODES: Record<Mode, string> = { new: "신규", review: "복습", mixed: "혼합", random: "전체 랜덤" };
export const SCOPES: Record<ExamScope, string> = {
  learned: "학습한 구동사 먼저",
  all: "전체 구동사",
  review: "복습 필요",
  favorite: "즐겨찾기",
};
const LEARN: Record<LearnFilter, string> = { all: "전체", unlearned: "미학습", learned: "학습 완료", favorite: "즐겨찾기" };

function Choices<T extends string>({ label, options, value, onChange }: {
  label: string;
  options: Record<T, string>;
  value: T;
  onChange: (v: T) => void;
}) {
  return (
    <fieldset>
      <legend>{label}</legend>
      <div className="chips">
        {(Object.entries(options) as [T, string][]).map(([id, text]) => (
          <button key={id} type="button" aria-pressed={value === id} onClick={() => onChange(id)}>
            {text}
          </button>
        ))}
      </div>
    </fieldset>
  );
}

function Select({ label, value, options, onChange }: {
  label: string;
  value: string;
  options: [string, string][];
  onChange: (v: string) => void;
}) {
  return (
    <label className="field">
      {label}
      <select value={value} onChange={(e) => onChange(e.target.value)}>
        {options.map(([v, text]) => <option key={v} value={v}>{text}</option>)}
      </select>
    </label>
  );
}

function NumberField({ label, value, min, max, onChange }: {
  label: string;
  value: number;
  min: number;
  max: number;
  onChange: (n: number) => void;
}) {
  const [text, setText] = useState(String(value));
  const commit = () => {
    const n = Math.round(Number(text));
    const ok = text.trim() && Number.isFinite(n) ? Math.min(max, Math.max(min, n)) : value;
    setText(String(ok));
    onChange(ok);
  };
  return (
    <label className="field">
      {label}
      <input type="number" inputMode="numeric" min={min} max={max} value={text}
        onChange={(e) => setText(e.target.value)} onBlur={commit}
        onKeyDown={(e) => e.key === "Enter" && commit()} />
    </label>
  );
}

function Reset() {
  const [asking, setAsking] = useState(false);
  return asking ? (
    <div className="reset">
      <p>세 탭의 학습 기록, 즐겨찾기, 설정이 모두 지워지고 되돌릴 수 없어요.</p>
      <button type="button" className="text-button" onClick={() => setAsking(false)}>취소</button>
      <button type="button" className="text-button danger" onClick={() => { update(initialState); setAsking(false); }}>모두 지우기</button>
    </div>
  ) : (
    <button type="button" className="text-button danger" onClick={() => setAsking(true)}>학습 기록 초기화</button>
  );
}

const SampleNote = ({ count, unit }: { count: number; unit: string }) => (
  <p className="note">지금은 예시 콘텐츠 {count}{unit}만 들어 있고 아직 사람 검수를 받지 않았어요. 기록은 이 브라우저에만 저장돼요.</p>
);

export function StudySettings({ state, track, now }: { state: StudyState; track: Track; now: number }) {
  const session = state.sessions[track];
  const own = cards.filter((c) => c.track === track);
  const pool = filteredCards(state, track, cards);
  const change = (patch: Partial<Session>) =>
    update((s) => withNext(patchSession(s, track, { ...patch, seen: [] }), track, cards, Date.now()));
  const list = (key: "topic" | "pattern"): [string, string][] =>
    [ALL, ...new Set(own.map((c) => c[key]))].map((v) => [v, v]);

  return (
    <>
      {track === "exam" ? (
        <Choices label="시험 범위" options={SCOPES} value={session.scope} onChange={(scope) => change({ scope })} />
      ) : (
        <Choices label="학습 모드" options={MODES} value={session.mode} onChange={(mode) => change({ mode })} />
      )}
      <Select label="주제" value={session.topic} options={list("topic")} onChange={(topic) => change({ topic })} />
      <Select label="난이도" value={String(session.difficulty)} options={[["0", ALL], ["1", "쉬움"], ["2", "보통"], ["3", "어려움"]]}
        onChange={(v) => change({ difficulty: Number(v) })} />
      {track === "sentence" && (
        <Select label="문장 구조" value={session.pattern} options={list("pattern")} onChange={(pattern) => change({ pattern })} />
      )}
      {track !== "exam" && (
        <label className="field">
          즐겨찾기만 보기
          <input type="checkbox" checked={session.favoritesOnly} onChange={(e) => change({ favoritesOnly: e.target.checked })} />
        </label>
      )}
      <NumberField key={`goal-${state.goals[track]}`} label="오늘 목표 문제 수" min={1} max={1000} value={state.goals[track]}
        onChange={(n) => update((s) => ({ ...s, goals: { ...s.goals, [track]: n } }))} />
      {track !== "exam" && session.mode === "mixed" && (
        <NumberField key={`ratio-${state.reviewRatio}`} label="복습 비율(%)" min={0} max={100} value={state.reviewRatio}
          onChange={(n) => update((s) => ({ ...s, reviewRatio: n }))} />
      )}
      <dl className="counts">
        <div><dt>남은 신규</dt><dd>{pool.filter((c) => !state.cards[c.id]).length}</dd></div>
        <div><dt>지금 복습할 문제</dt><dd>{pool.filter((c) => isDue(state, c.id, now)).length}</dd></div>
      </dl>
      <SampleNote count={own.length} unit="문제" />
      <Reset />
    </>
  );
}

export function LearnSettings({ state }: { state: StudyState }) {
  const change = (patch: Partial<StudyState["learn"]>) => update((s) => ({ ...s, learn: { ...s.learn, ...patch } }));
  const list = filteredSenses(state, senses);
  return (
    <>
      <label className="search">
        <span>구동사나 뜻 검색</span>
        <input type="search" value={state.learn.query} onChange={(e) => change({ query: e.target.value })} />
      </label>
      <Choices label="보기" options={LEARN} value={state.learn.filter} onChange={(filter) => change({ filter })} />
      <ul className="sense-list">
        {list.map((x) => (
          <li key={x.id}>
            <button type="button" aria-current={state.learn.senseId === x.id || undefined}
              onClick={(e) => { change({ senseId: x.id }); e.currentTarget.closest("dialog")?.close(); }}>
              <b>{x.verb}</b>
              <span>{x.meaning}</span>
              {state.senses[x.id]?.learnedAt && <small>완료</small>}
            </button>
          </li>
        ))}
      </ul>
      {!list.length && <p className="note">조건에 맞는 구동사가 없어요.</p>}
      <p className="note">실제 사용 빈도는 아직 확인하지 않아 순위 없이 보여 줘요.</p>
      <SampleNote count={senses.length} unit="개 의미" />
      <Reset />
    </>
  );
}
