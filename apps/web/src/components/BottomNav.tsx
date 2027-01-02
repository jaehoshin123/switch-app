"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useExamOpen } from "./ExamLayer";
import { Icon } from "./icons";

const TABS = [
  { href: "/words", label: "영단어", icon: "word" },
  { href: "/sentences", label: "문장 한영 전환", icon: "swap" },
  { href: "/phrasal-verbs", label: "구동사", icon: "speak" },
  { href: "/images", label: "이미지 전환", icon: "image" },
  { href: "/me", label: "마이페이지", icon: "user" },
] as const;

export function BottomNav() {
  const now = usePathname();
  const examOpen = useExamOpen();
  const path = now === "/" ? "/sentences" : ["/login", "/signup", "/forgot-password"].includes(now) ? "/me" : now;
  return (
    <nav className="bottom-nav" aria-label="학습 메뉴" inert={examOpen}>
      {TABS.map((t) => (
        <Link key={t.href} href={t.href} className={t.icon === "user" ? "ring" : undefined} aria-current={path.startsWith(t.href) ? "page" : undefined}>
          <span className="nav-icon"><Icon name={t.icon} /></span>
          <span className="nav-label">{t.label}</span>
        </Link>
      ))}
    </nav>
  );
}
