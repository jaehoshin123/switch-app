"use client";

import Link from "next/link";
import { useState } from "react";
import { useAccount, useHome } from "@/data/api";
import { levelOf, monthCells, shiftMonth } from "@/domain/calendar";
import type { Account, Home, Today, Track } from "@/domain/types";
import { Icon } from "./icons";
import { Offline, Screen, Waiting } from "./Screen";

const TITLE = "홈";
const TRACKS: Record<Track, { label: string; href: string }> = {
  word: { label: "영단어", href: "/words" },
  sentence: { label: "문장 한영 전환", href: "/sentences" },
  exam: { label: "구동사", href: "/phrasal-verbs" },
  image: { label: "이미지 전환", href: "/images" },
};
const WEEK = ["일", "월", "화", "수", "목", "금", "토"];

export function HomeScreen() {
  const now = useHome(null);
  const { account, failed, reload, logout } = useAccount();
  const offline = failed || now.failed;
  const retry = () => { void reload(); void now.reload(); };

  if (!now.home || !account) return <Waiting title={TITLE} failed={offline} onRetry={retry} />;
  return (
    <Screen title={TITLE} settings={null} action={null}>
      <div className="home">
        {offline && <Offline onRetry={retry} />}
        <h2 className="greeting">안녕하세요{account.profile && <>, {account.profile.name}님</>}</h2>
        <TodayCard today={now.home.today} />
        <Calendar key={now.home.day.slice(0, 7)} now={now.home} />
        <dl className="counts">
          <div><dt>지금까지 푼 문제</dt><dd>{account.answered}</dd></div>
          <div><dt>학습한 구동사 뜻</dt><dd>{account.learned}</dd></div>
        </dl>
        <AccountBox account={account} logout={logout} />
      </div>
    </Screen>
  );
}

function TodayCard({ today }: { today: Today[] }) {
  // 한 탭을 더 풀었다고 다른 탭을 한 것으로 치지 않는다.
  const done = today.reduce((sum, t) => sum + Math.min(t.done, t.target), 0);
  const target = today.reduce((sum, t) => sum + t.target, 0);
  const carried = today.reduce((sum, t) => sum + t.carried, 0);
  const reviews = today.reduce((sum, t) => sum + t.reviews, 0);
  return (
    <section className="panel" aria-labelledby="today-title">
      <div className="panel-head">
        <h3 id="today-title">오늘 학습</h3>
        <span><b>{done}</b> / {target}</span>
      </div>
      <progress value={target ? done : 1} max={target || 1} aria-label="오늘 진행도" />
      <ul className="today-list">
        {today.map((t) => (
          <li key={t.track}>
            <Link href={TRACKS[t.track].href}>
              <span>{TRACKS[t.track].label}</span>
              {t.done >= t.target ? <em>완료</em> : <span className="amount"><b>{t.done}</b> / {t.target}</span>}
              <Icon name="next" />
            </Link>
          </li>
        ))}
      </ul>
      <p className="note">
        {done >= target ? "오늘 할 양을 다 했어요." : `새 문제 ${target - reviews}개${reviews ? `, 복습 ${reviews}개` : ""}예요.`}
        {carried > 0 && ` 전에 못 한 ${carried}개가 넘어왔어요.`}
      </p>
    </section>
  );
}

const koreanDate = (date: string) => `${Number(date.slice(5, 7))}월 ${Number(date.slice(8))}일`;

function Calendar({ now }: { now: Home }) {
  const thisMonth = now.day.slice(0, 7);
  const [month, setMonth] = useState(thisMonth);
  const [picked, setPicked] = useState(now.day);
  // 이번 달은 위에서 받은 것을 쓰고, 지난달만 따로 받는다.
  const other = useHome(month === thisMonth ? null : month);
  const days = new Map((month === thisMonth ? now : other.home)?.days.map((d) => [d.date, d]));
  const move = (by: number) => {
    const next = shiftMonth(month, by);
    setMonth(next);
    setPicked(next === thisMonth ? now.day : "");
  };
  const studied = [...days.values()].filter((d) => d.solved).length;
  const full = [...days.values()].filter((d) => levelOf(d) === "full").length;
  const detail = days.get(picked);

  return (
    <section className="panel" aria-label="학습 달력">
      <div className="panel-head month-head">
        <button type="button" className="icon-button" aria-label="이전 달" onClick={() => move(-1)}><Icon name="prev" /></button>
        <h3 aria-live="polite">{Number(month.slice(0, 4))}년 {Number(month.slice(5))}월</h3>
        <button type="button" className="icon-button" aria-label="다음 달" disabled={month === thisMonth} onClick={() => move(1)}><Icon name="next" /></button>
      </div>
      {other.failed && <Offline onRetry={other.reload} />}
      <div className="calendar">
        {WEEK.map((w) => <span key={w} className="week" aria-hidden="true">{w}</span>)}
        {monthCells(month).map((date, i) => {
          if (!date) return <span key={i} />;
          const level = levelOf(days.get(date));
          const text = { none: "학습 안 함", some: "학습함", full: "목표 완료" }[level];
          return (
            <button key={date} type="button" className={`day ${level}`} disabled={date > now.day}
              aria-label={`${koreanDate(date)}, ${text}`} aria-pressed={picked === date}
              aria-current={date === now.day ? "date" : undefined} onClick={() => setPicked(date)}>
              {Number(date.slice(8))}
            </button>
          );
        })}
      </div>
      <p className="day-detail" aria-live="polite">
        {picked
          ? <><b>{koreanDate(picked)}</b> {detail?.solved ? `${detail.solved}문제 풀었어요${detail.target ? ` · 목표 ${detail.done}/${detail.target}` : ""}` : "푼 문제가 없어요"}</>
          : "날짜를 누르면 그날 기록을 볼 수 있어요"}
      </p>
      <p className="legend">
        <span><i className="some" />학습한 날 {studied}일</span>
        <span><i className="full" />목표 완료 {full}일</span>
      </p>
    </section>
  );
}

function AccountBox({ account, logout }: { account: Account; logout: () => Promise<string | null> }) {
  const [error, setError] = useState<string | null>(null);
  const { profile } = account;
  if (!profile)
    return (
      <section className="panel guest" aria-label="계정">
        <p>지금 기록은 이 브라우저에만 이어져요. 가입하면 계정에 저장돼요.</p>
        <Link href="/signup" className="text-button">회원가입</Link>
        <Link href="/login" className="text-button">로그인</Link>
      </section>
    );
  return (
    <section aria-label="계정">
      <dl className="details">
        <div><dt>아이디</dt><dd>{profile.username}</dd></div>
        <div><dt>이메일</dt><dd>{profile.email}</dd></div>
        <div><dt>가입일</dt><dd>{new Date(profile.createdAt).toLocaleDateString("ko-KR", { dateStyle: "long" })}</dd></div>
      </dl>
      {error && <p className="form-error" role="alert">{error}</p>}
      <button type="button" className="text-button danger" onClick={async () => setError(await logout())}>로그아웃</button>
    </section>
  );
}
