"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Offline, Screen, Waiting } from "@/components/Screen";
import { useAccount } from "@/data/api";
import type { Account } from "@/domain/types";

const TITLE = "마이페이지";

export default function MyPage() {
  const { account, failed, reload, logout } = useAccount();
  const [error, setError] = useState<string | null>(null);
  const router = useRouter();
  const guest = !!account && !account.profile;

  useEffect(() => {
    if (guest) router.replace("/login");
  }, [guest, router]);

  if (!account?.profile) return <Waiting title={TITLE} failed={failed} onRetry={reload} />;

  return (
    <Screen title={TITLE} settings={null} action={null}>
      <div className="account">
        {failed && <Offline onRetry={reload} />}
        <Profile profile={account.profile} />
        <Records account={account} />
        <dl className="details">
          <div><dt>아이디</dt><dd>{account.profile.username}</dd></div>
          <div><dt>이메일</dt><dd>{account.profile.email}</dd></div>
          <div><dt>가입일</dt><dd>{new Date(account.profile.createdAt).toLocaleDateString("ko-KR", { dateStyle: "long" })}</dd></div>
        </dl>
        {error && <p className="form-error" role="alert">{error}</p>}
        <button type="button" className="text-button danger" onClick={async () => setError(await logout())}>로그아웃</button>
      </div>
    </Screen>
  );
}

const Profile = ({ profile }: { profile: NonNullable<Account["profile"]> }) => (
  <div className="profile">
    <span className="avatar" aria-hidden="true">{[...profile.name][0]}</span>
    <div>
      <h2>{profile.name}</h2>
      <p>{profile.email}</p>
    </div>
  </div>
);

const Records = ({ account }: { account: Account }) => (
  <dl className="counts">
    <div><dt>지금까지 푼 문제</dt><dd>{account.answered}</dd></div>
    <div><dt>학습한 구동사 뜻</dt><dd>{account.learned}</dd></div>
  </dl>
);
