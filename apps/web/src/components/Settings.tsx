"use client";

import { useState } from "react";
import { resetProgress, useSenses } from "@/data/api";
import { updateUi, useUi } from "@/data/ui-state";
import { filterSenses } from "@/domain/senses";
import type { Filters, LearnFilter, Mode, Scope, Study, Track } from "@/domain/types";
import { Offline } from "./Screen";

export const MODES: Record<Mode, string> = { auto: "이어서 학습", new: "신규", review: "복습", mixed: "혼합", random: "전체 랜덤" };
export const SCOPES: Record<Scope, string> = {
  learned: "이어서 학습",
  all: "전체 구동사",
  review: "복습 필요",
  favorite: "즐겨찾기",
};
const LEARN: Record<LearnFilter, string> = { all: "전체", unlearned: "미학습", learned: "학습 완료", favorite: "즐겨찾기" };
const ALL: [string, string] = ["", "전체"];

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
    if (ok !== value) onChange(ok);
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

function Reset({ onDone }: { onDone: () => void }) {
  const [step, setStep] = useState<"idle" | "asking" | "failed">("idle");
  const reset = async () => {
    const done = await resetProgress();
    setStep(done ? "idle" : "failed");
    if (done) onDone();
  };
  return step === "idle" ? (
    <button type="button" className="text-button danger" onClick={() => setStep("asking")}>학습 기록 초기화</button>
  ) : (
    <div className="reset">
      <p>모든 탭의 학습 기록, 즐겨찾기, 설정이 모두 지워지고 되돌릴 수 없어요.</p>
      {step === "failed" && <p role="alert">지우지 못했어요. 서버 연결을 확인해 주세요.</p>}
      <button type="button" className="text-button" onClick={() => setStep("idle")}>취소</button>
      <button type="button" className="text-button danger" onClick={reset}>모두 지우기</button>
    </div>
  );
}

const SampleNote = ({ count, unit }: { count: number; unit: string }) => (
  <p className="note">지금은 예시 콘텐츠 {count}{unit}만 들어 있고 아직 사람 검수를 받지 않았어요.</p>
);

export function StudySettings({ study, track, onChange, onShowSense, onReset }: {
  study: Study;
  track: Track;
  onChange: (filters: Partial<Filters>) => void;
  onShowSense: (senseId: string) => void;
  onReset: () => void;
}) {
  const { filters } = study;
  const list = (values: string[]): [string, string][] => [ALL, ...values.map((v): [string, string] => [v, v])];
  return (
    <>
      {track === "exam" ? (
        <Choices label="학습 모드" options={SCOPES} value={filters.scope} onChange={(scope) => onChange({ scope })} />
      ) : (
        <Choices label="학습 모드" options={MODES} value={filters.mode} onChange={(mode) => onChange({ mode })} />
      )}
      <Select label="주제" value={filters.topic ?? ""} options={list(study.topics)} onChange={(v) => onChange({ topic: v || null })} />
      <Select label="난이도" value={String(filters.difficulty ?? "")} options={[ALL, ["1", "쉬움"], ["2", "보통"], ["3", "어려움"]]}
        onChange={(v) => onChange({ difficulty: v ? Number(v) : null })} />
      {(track === "sentence" || track === "word") && (
        <Select label={track === "word" ? "품사" : "문장 구조"} value={filters.pattern ?? ""} options={list(study.patterns)} onChange={(v) => onChange({ pattern: v || null })} />
      )}
      {track !== "exam" && (
        <label className="field">
          즐겨찾기만 보기
          <input type="checkbox" checked={filters.favoritesOnly} onChange={(e) => onChange({ favoritesOnly: e.target.checked })} />
        </label>
      )}
      <NumberField key={`goal-${filters.goal}`} label="하루 새 문제 수" min={1} max={1000} value={filters.goal}
        onChange={(goal) => onChange({ goal })} />
      <p className="note">복습할 문제는 여기에 더해져요. 못 한 새 문제는 다음 날로 넘어가요.</p>
      {track !== "exam" && filters.mode === "mixed" && (
        <NumberField key={`ratio-${filters.reviewRatio}`} label="복습 비율(%)" min={0} max={100} value={filters.reviewRatio}
          onChange={(reviewRatio) => onChange({ reviewRatio })} />
      )}
      <dl className="counts">
        <div><dt>남은 신규</dt><dd>{study.freshCount}</dd></div>
        <div><dt>지금 복습할 표현</dt><dd>{study.dueCount}</dd></div>
      </dl>
      {track === "exam" && <SenseList onShow={onShowSense} />}
      <SampleNote count={study.total} unit={track === "word" ? "단어" : "문제"} />
      <Reset onDone={onReset} />
    </>
  );
}

/** 구동사 목록. 고르면 그 구동사 카드를 바로 보여 준다. */
function SenseList({ onShow }: { onShow: (senseId: string) => void }) {
  const ui = useUi();
  const { senses, failed, reload } = useSenses();
  if (!ui || !senses) return failed ? <Offline onRetry={reload} /> : null;
  const { learn } = ui;
  const change = (patch: Partial<typeof learn>) => updateUi((s) => ({ ...s, learn: { ...s.learn, ...patch } }));
  const list = filterSenses(senses, learn.filter, learn.query);
  return (
    <>
      <label className="search">
        <span>구동사나 뜻 검색</span>
        <input type="search" value={learn.query} onChange={(e) => change({ query: e.target.value })} />
      </label>
      <Choices label="구동사 목록" options={LEARN} value={learn.filter} onChange={(filter) => change({ filter })} />
      <ul className="sense-list">
        {list.map((x) => (
          <li key={x.id}>
            <button type="button" onClick={(e) => { onShow(x.id); e.currentTarget.closest("dialog")?.close(); }}>
              <b>{x.verb}</b>
              <span>{x.meaning}</span>
              {x.learned && <small>완료</small>}
            </button>
          </li>
        ))}
      </ul>
      {!list.length && <p className="note">조건에 맞는 구동사가 없어요.</p>}
      <p className="note">실제 사용 빈도는 아직 확인하지 않아 순위 없이 보여 줘요.</p>
    </>
  );
}
