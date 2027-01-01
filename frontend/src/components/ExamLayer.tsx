"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";
import { StudyScreen } from "./StudyScreen";

const LEARN = "/phrasal-verbs";
const EXAM = "/phrasal-verbs/exam";

// 학습 화면에서 열었으면 나갈 때 뒤로 가기를 해서, 방문 기록에 같은 화면이 쌓이지 않게 한다.
let openedFromLearn = false;

export const useExamOpen = () => usePathname() === EXAM;

export function useStartExam() {
  const router = useRouter();
  return () => {
    openedFromLearn = true;
    router.push(EXAM);
  };
}

/** 앱 위를 덮는 활용 시험. 나가도 지금 문제는 서버에 남아 있어 이어서 풀 수 있다. */
export function ExamLayer() {
  const router = useRouter();
  const exit = () => {
    if (openedFromLearn) router.back();
    else router.replace(LEARN);
    openedFromLearn = false;
  };

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape" && !document.querySelector("dialog[open]")) exit();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  return (
    <div className="layer">
      <section className="layer-panel" aria-label="활용 시험">
        <StudyScreen track="exam" title="활용 시험" onExit={exit} />
      </section>
    </div>
  );
}
