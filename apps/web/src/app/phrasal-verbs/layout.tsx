import type { ReactNode } from "react";
import { LearnScreen } from "@/components/LearnScreen";

/** 학습 화면은 그대로 두고, 시험은 그 위를 덮는 화면으로 연다. */
export default function PhrasalVerbsLayout({ children }: { children: ReactNode }) {
  return (
    <>
      <LearnScreen />
      {children}
    </>
  );
}
