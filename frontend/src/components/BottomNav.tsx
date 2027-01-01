"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Icon } from "./icons";

const TABS = [
  { href: "/sentences", label: "한영 전환", icon: "swap" },
  { href: "/phrasal-verbs", label: "구동사", icon: "book" },
  { href: "/images", label: "이미지 전환", icon: "image" },
] as const;

export function BottomNav() {
  const path = usePathname();
  return (
    <nav className="bottom-nav" aria-label="학습 메뉴">
      {TABS.map((t) => (
        <Link key={t.href} href={t.href} aria-current={(path === "/" ? "/sentences" : path).startsWith(t.href) ? "page" : undefined}>
          <Icon name={t.icon} />
          {t.label}
        </Link>
      ))}
    </nav>
  );
}
