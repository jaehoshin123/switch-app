"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect, type ReactNode } from "react";
import { useAccount } from "@/data/api";
import { BottomNav } from "./BottomNav";
import { Waiting } from "./Screen";

const AUTH_PAGES = ["/login", "/signup", "/forgot-password"];

/** 로그인 전에는 로그인, 회원가입, 비밀번호 찾기 화면만 보여 준다. */
export function AppShell({ children }: { children: ReactNode }) {
  const path = usePathname();
  const router = useRouter();
  const { account, failed, reload } = useAccount();
  const open = AUTH_PAGES.includes(path);
  const guest = !!account && !account.profile;

  useEffect(() => {
    if (guest && !open) router.replace("/login");
  }, [guest, open, router]);

  if (open) return children;
  if (!account?.profile) return <Waiting title="Switch" failed={failed} onRetry={reload} />;
  return <>{children}<BottomNav /></>;
}
