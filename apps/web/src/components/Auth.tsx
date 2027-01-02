"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent, type InputHTMLAttributes } from "react";
import { resetPassword, sendResetCode, useAccount } from "@/data/api";
import { Icon } from "./icons";
import { Waiting } from "./Screen";

type Fields = Record<string, string>;
type Send = (body: Fields) => Promise<string | null>;

/** 로그인과 회원가입이 함께 쓰는 처리. 로그인된 상태면 홈으로 보낸다. */
function useAuth() {
  const { account, failed, reload, login, signup } = useAccount();
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const signedIn = !!account?.profile;

  useEffect(() => {
    if (signedIn) router.replace("/");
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

const NewPassword = ({ label }: { label: string }) => (
  <>
    <PasswordField label={label} name="password" autoComplete="new-password" minLength={8} hint="8자 이상" />
    <PasswordField label={`${label} 확인`} name="confirm" autoComplete="new-password" />
  </>
);

const MISMATCH = "비밀번호가 서로 달라요. 다시 확인해 주세요.";

/** 비밀번호 두 칸이 다르면 null */
function confirmed(e: FormEvent<HTMLFormElement>) {
  const { confirm, ...body } = fields(e);
  if (confirm === body.password) return body;
  e.currentTarget.querySelector<HTMLInputElement>("[name=confirm]")?.focus();
  return null;
}

const AuthTop = ({ title }: { title: string }) => (
  <header className="top auth-top">
    <Link href="/login" className="icon-button" aria-label="로그인으로 돌아가기"><Icon name="prev" /></Link>
    <h1>{title}</h1>
  </header>
);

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
        <Link href="/forgot-password" className="auth-forgot">비밀번호를 잊으셨나요?</Link>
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
    const body = confirmed(e);
    if (body) void auth.submit(auth.signup, body);
    else auth.setError(MISMATCH);
  };

  return (
    <>
      <AuthTop title="회원가입" />
      <main className="auth">
        <form onSubmit={submit}>
          <Field label="아이디" name="username" autoComplete="username" autoCapitalize="none" spellCheck={false}
            pattern="[A-Za-z0-9_]{4,20}" title="영문, 숫자, 밑줄(_)로 4~20자" hint="영문, 숫자, 밑줄(_)로 4~20자" />
          <NewPassword label="비밀번호" />
          <Field label="이름" name="name" autoComplete="name" maxLength={50} />
          <Field label="이메일" name="email" type="email" autoComplete="email" maxLength={254} />
          <FormError text={auth.error} />
          <button type="submit" className="primary" disabled={auth.busy}>가입하기</button>
        </form>
        <p className="note">쓴 답은 채점을 위해 Google AI로 보내져요. 답에 개인정보는 쓰지 마세요.</p>
        {auth.hasRecords && <p className="note">이 브라우저에서 학습한 기록이 새 계정에 이어져요.</p>}
        <p className="auth-switch">이미 계정이 있으신가요? <Link href="/login">로그인</Link></p>
      </main>
    </>
  );
}

/** 이메일로 인증번호를 받고, 그 번호로 새 비밀번호를 정한다. */
export function ForgotPasswordScreen() {
  const [email, setEmail] = useState("");
  const [step, setStep] = useState<"email" | "code" | "done">("email");
  const [message, setMessage] = useState<{ text: string; error: boolean } | null>(null);
  const [busy, setBusy] = useState(false);

  const run = async (job: Promise<string | null>, onDone: () => void) => {
    setBusy(true);
    const error = await job;
    setBusy(false);
    setMessage(error ? { text: error, error: true } : null);
    if (!error) onDone();
  };
  const send = (e: FormEvent<HTMLFormElement>) => {
    const body = fields(e);
    setEmail(body.email);
    void run(sendResetCode(body), () => setStep("code"));
  };
  const resend = () =>
    void run(sendResetCode({ email }), () =>
      setMessage({ text: "인증번호를 다시 요청했어요. 1분 안에 다시 요청했다면 먼저 받은 번호를 써 주세요.", error: false }));
  const reset = (e: FormEvent<HTMLFormElement>) => {
    const body = confirmed(e);
    if (body) void run(resetPassword({ ...body, email }), () => setStep("done"));
    else setMessage({ text: MISMATCH, error: true });
  };
  const notice = message && (message.error ? <FormError text={message.text} /> : <p role="status">{message.text}</p>);

  return (
    <>
      <AuthTop title="비밀번호 찾기" />
      <main className="auth">
        {step === "email" && (
          <form key="email" onSubmit={send}>
            <p>가입할 때 쓴 이메일로 인증번호를 보내 드려요. 아이디도 함께 알려 드려요.</p>
            <Field label="이메일" name="email" type="email" autoComplete="email" maxLength={254} defaultValue={email} />
            {notice}
            <button type="submit" className="primary" disabled={busy}>인증번호 받기</button>
          </form>
        )}
        {step === "code" && (
          <>
            <form key="code" onSubmit={reset}>
              <p><b>{email}</b>로 가입한 계정이 있으면 인증번호가 도착해요. 10분 동안 쓸 수 있어요.</p>
              <Field label="인증번호" name="code" inputMode="numeric" autoComplete="one-time-code" pattern="\s*[0-9]{8}\s*" title="숫자 8자리" hint="숫자 8자리" />
              <NewPassword label="새 비밀번호" />
              {notice}
              <button type="submit" className="primary" disabled={busy}>비밀번호 바꾸기</button>
            </form>
            <p className="auth-switch">메일이 오지 않았나요? <button type="button" className="text-button" disabled={busy} onClick={resend}>다시 받기</button></p>
            <p className="auth-switch"><button type="button" className="text-button" onClick={() => { setMessage(null); setStep("email"); }}>이메일 다시 입력</button></p>
          </>
        )}
        {step === "done" && (
          <div className="auth-done" role="status">
            <p>비밀번호를 바꿨어요. 모든 기기에서 로그아웃했으니 새 비밀번호로 로그인해 주세요.</p>
            <Link href="/login" className="primary">로그인하기</Link>
          </div>
        )}
      </main>
    </>
  );
}
