"use client";

import { useState, type FormEvent } from "react";
import { Offline, Screen, Waiting } from "@/components/Screen";
import { useAccount } from "@/data/api";
import type { Account } from "@/domain/types";

const TITLE = "마이페이지";

export default function MyPage() {
  const { account, failed, reload, login, signup, logout } = useAccount();
  const [error, setError] = useState<string | null>(null);
  if (!account) return <Waiting title={TITLE} failed={failed} onRetry={reload} />;

  return (
    <Screen title={TITLE} settings={null} action={null}>
      <div className="account">
        {failed && <Offline onRetry={reload} />}
        {account.profile ? (
          <>
            <Profile profile={account.profile} />
            <Records account={account} />
            <dl className="details">
              <div><dt>아이디</dt><dd>{account.profile.username}</dd></div>
              <div><dt>이메일</dt><dd>{account.profile.email}</dd></div>
              <div><dt>가입일</dt><dd>{new Date(account.profile.createdAt).toLocaleDateString("ko-KR", { dateStyle: "long" })}</dd></div>
            </dl>
            {error && <p className="form-error" role="alert">{error}</p>}
            <button type="button" className="text-button danger" onClick={async () => setError(await logout())}>로그아웃</button>
          </>
        ) : (
          <SignIn hasRecords={account.answered + account.learned > 0} login={login} signup={signup} />
        )}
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

type Send = (body: Record<string, string>) => Promise<string | null>;

function SignIn({ hasRecords, login, signup }: { hasRecords: boolean; login: Send; signup: Send }) {
  const [mode, setMode] = useState<"login" | "signup">("login");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const joining = mode === "signup";

  const submit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const body = Object.fromEntries(new FormData(e.currentTarget)) as Record<string, string>;
    setBusy(true);
    setError(await (joining ? signup : login)(body));
    setBusy(false);
  };

  return (
    <>
      <div className="segmented" role="group" aria-label="로그인 또는 회원가입">
        {([["login", "로그인"], ["signup", "회원가입"]] as const).map(([id, label]) => (
          <button key={id} type="button" aria-pressed={mode === id} onClick={() => { setMode(id); setError(null); }}>{label}</button>
        ))}
      </div>
      <form onSubmit={submit}>
        {joining && (
          <>
            <label className="input"><span>이름</span><input name="name" autoComplete="name" required maxLength={50} /></label>
            <label className="input"><span>이메일</span><input name="email" type="email" autoComplete="email" required maxLength={254} /></label>
          </>
        )}
        <label className="input">
          <span>아이디</span>
          <input name="username" autoComplete="username" autoCapitalize="none" spellCheck={false} required
            {...(joining && { pattern: "[A-Za-z0-9_]{4,20}", title: "영문, 숫자, 밑줄(_)로 4~20자" })} />
          {joining && <small>영문, 숫자, 밑줄(_)로 4~20자</small>}
        </label>
        <label className="input">
          <span>비밀번호</span>
          <input name="password" type="password" autoComplete={joining ? "new-password" : "current-password"} required
            maxLength={128} minLength={joining ? 8 : undefined} />
          {joining && <small>8자 이상</small>}
        </label>
        {error && <p className="form-error" role="alert">{error}</p>}
        <button type="submit" className="primary" disabled={busy}>{joining ? "가입하기" : "로그인"}</button>
      </form>
      <p className="note">
        {joining
          ? "지금까지 이 브라우저에서 푼 기록이 새 계정에 이어져요."
          : hasRecords
            ? "로그인하면 계정의 기록으로 바뀌어요. 지금 이 브라우저의 기록을 남기려면 회원가입을 해 주세요."
            : "로그인하지 않아도 학습할 수 있어요. 계정이 있으면 기록이 계정별로 저장돼요."}
      </p>
    </>
  );
}
