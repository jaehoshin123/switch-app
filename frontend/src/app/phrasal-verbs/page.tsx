"use client";

import { LearnScreen } from "@/components/LearnScreen";
import { StudyScreen } from "@/components/StudyScreen";
import { update, useStudy } from "@/store/study-store";

const TABS = [
  ["learn", "구동사 학습"],
  ["exam", "활용 시험"],
] as const;

export default function PhrasalVerbsPage() {
  const state = useStudy();
  const tab = state?.verbTab ?? "learn";
  const tabs = (
    <div className="segmented" role="group" aria-label="구동사 연습 방식">
      {TABS.map(([id, label]) => (
        <button key={id} type="button" aria-pressed={tab === id} onClick={() => update((s) => ({ ...s, verbTab: id }))}>
          {label}
        </button>
      ))}
    </div>
  );
  return tab === "learn" ? (
    <LearnScreen tabs={tabs} />
  ) : (
    <StudyScreen track="exam" title="구동사" tabs={tabs} />
  );
}
