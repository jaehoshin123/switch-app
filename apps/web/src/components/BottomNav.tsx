"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Icon } from "./icons";

const TABS = [
  { href: "/words", label: "영단어", icon: "word" },
  { href: "/sentences", label: "문장 한영 전환", icon: "swap" },
  { href: "/", label: "홈", icon: "home" },
  { href: "/phrasal-verbs", label: "구동사", icon: "speak" },
  { href: "/images", label: "이미지 전환", icon: "image" },
] as const;

export function BottomNav() {
  const path = usePathname();
  // 로그인 화면들은 홈에서 연다.
  const now = TABS.find((t) => t.href !== "/" && path.startsWith(t.href))?.href ?? "/";
  return (
    <nav className="bottom-nav" aria-label="학습 메뉴">
      {TABS.map((t) => (
        <Link key={t.href} href={t.href} className={t.icon === "home" ? "ring" : undefined} aria-current={now === t.href ? "page" : undefined}>
          <span className="nav-icon"><Icon name={t.icon} /></span>
          <span className="nav-label">{t.label}</span>
        </Link>
      ))}
    </nav>
  );
}
