"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent, type InputHTMLAttributes } from "react";
import { useAccount } from "@/data/api";
import { Icon } from "./icons";
import { Waiting } from "./Screen";

type Fields = Record<string, string>;
type Send = (body: Fields) => Promise<string | null>;

/** 로그인과 회원가입이 함께 쓰는 처리. 로그인된 상태면 마이페이지로 보낸다. */
function useAuth() {
  const { account, failed, reload, login, signup } = useAccount();
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const signedIn = !!account?.profile;

  useEffect(() => {
    if (signedIn) router.replace("/me");
  }, [signedIn, router]);

  const submit = async (send: Send, body: Fields) => {
    setBusy(true);
    setError(await send(body));
    setBusy(false);
  };
  return {
    ready: !!account && !signedIn,
    hasRecords: !!account && account.answered + account.learned > 0,
    failed, reload, login, signup, error, setError, busy, submit,
  };
}

const fields = (e: FormEvent<HTMLFormElement>) => {
  e.preventDefault();
  return Object.fromEntries(new FormData(e.currentTarget)) as Fields;
};

function Field({ label, hint, ...input }: { label: string; hint?: string } & InputHTMLAttributes<HTMLInputElement>) {
  return (
    <label className="input">
      <span>{label}</span>
      <input required {...input} />
      {hint && <small>{hint}</small>}
    </label>
  );
}

function PasswordField({ label, hint, ...input }: { label: string; hint?: string } & InputHTMLAttributes<HTMLInputElement>) {
  const [shown, setShown] = useState(false);
  return (
    <div className="input password">
      <Field label={label} hint={hint} maxLength={128} {...input} type={shown ? "text" : "password"} />
      <button type="button" className="icon-button" aria-label={`${label} 표시`} aria-pressed={shown} onClick={() => setShown(!shown)}>
        <Icon name={shown ? "eyeOff" : "eye"} />
      </button>
    </div>
  );
}

const FormError = ({ text }: { text: string | null }) => text && <p className="form-error" role="alert">{text}</p>;

export function LoginScreen() {
  const auth = useAuth();
  if (!auth.ready) return <Waiting title="로그인" failed={auth.failed} onRetry={auth.reload} />;
  return (
    <main className="auth login">
      <div className="auth-logo">Switch</div>
      <h1 className="sr-only">로그인</h1>
      <form onSubmit={(e) => auth.submit(auth.login, fields(e))}>
        <Field label="아이디" name="username" autoComplete="username" autoCapitalize="none" spellCheck={false} />
        <PasswordField label="비밀번호" name="password" autoComplete="current-password" />
        <FormError text={auth.error} />
        <button type="submit" className="primary" disabled={auth.busy}>로그인</button>
      </form>
      <p className="auth-switch">아직 계정이 없으신가요? <Link href="/signup">회원가입</Link></p>
      {auth.hasRecords && <p className="note">로그인하면 계정의 기록으로 바뀌어요. 이 브라우저에서 학습한 기록을 남기려면 회원가입해 주세요.</p>}
    </main>
  );
}

export function SignupScreen() {
  const auth = useAuth();
  if (!auth.ready) return <Waiting title="회원가입" failed={auth.failed} onRetry={auth.reload} />;

  const submit = (e: FormEvent<HTMLFormElement>) => {
    const { confirm, ...body } = fields(e);
    if (confirm !== body.password) {
      auth.setError("비밀번호가 서로 달라요. 다시 확인해 주세요.");
      e.currentTarget.querySelector<HTMLInputElement>("[name=confirm]")?.focus();
      return;
    }
    void auth.submit(auth.signup, body);
  };

  return (
    <>
      <header className="top auth-top">
        <Link href="/login" className="icon-button" aria-label="로그인으로 돌아가기"><Icon name="prev" /></Link>
        <h1>회원가입</h1>
      </header>
      <main className="auth">
        <form onSubmit={submit}>
          <Field label="아이디" name="username" autoComplete="username" autoCapitalize="none" spellCheck={false}
            pattern="[A-Za-z0-9_]{4,20}" title="영문, 숫자, 밑줄(_)로 4~20자" hint="영문, 숫자, 밑줄(_)로 4~20자" />
          <PasswordField label="비밀번호" name="password" autoComplete="new-password" minLength={8} hint="8자 이상" />
          <PasswordField label="비밀번호 확인" name="confirm" autoComplete="new-password" />
          <Field label="이름" name="name" autoComplete="name" maxLength={50} />
          <Field label="이메일" name="email" type="email" autoComplete="email" maxLength={254} />
          <FormError text={auth.error} />
          <button type="submit" className="primary" disabled={auth.busy}>가입하기</button>
        </form>
        {auth.hasRecords && <p className="note">이 브라우저에서 학습한 기록이 새 계정에 이어져요.</p>}
        <p className="auth-switch">이미 계정이 있으신가요? <Link href="/login">로그인</Link></p>
      </main>
    </>
  );
}
