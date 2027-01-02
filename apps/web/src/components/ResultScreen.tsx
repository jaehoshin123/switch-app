"use client";

import Link from "next/link";
import { useResult } from "@/data/api";
import type { Result, Track } from "@/domain/types";
import { Icon } from "./icons";
import { Offline, Screen, Waiting } from "./Screen";
import { TRACKS } from "./tracks";

const REASONS = { again: "다시 풀었어요", hint: "힌트를 봤어요", typed: "철자가 달라요" };

const WRONG: Record<Track, string> = {
  word: "다시를 눌렀거나 철자를 다르게 쓴",
  sentence: "다시를 누른",
  exam: "다시를 눌렀거나 힌트를 본",
  image: "다시를 누른",
};

/** 한 탭의 오늘 정답률 */
export function ResultScreen({ track }: { track: Track }) {
  const { result, failed, reload } = useResult(track);
  const { label, href } = TRACKS[track];
  const title = `오늘 ${label}`;
  if (!result) return <Waiting title={title} back="/" failed={failed} onRetry={reload} />;

  const { done, target, correct, mistakes } = result;
  return (
    <Screen title={title} back="/" settings={null}
      action={<Link href={href} className="primary link-button">{done ? "이어서 학습하기" : "학습 시작하기"}</Link>}>
      {failed && <Offline onRetry={reload} />}
      <h2 className="result-title">{title}</h2>
      <Ring correct={correct} done={done} />
      <dl className="tally">
        <div><dt>푼 문제</dt><dd>{done} / {target}</dd></div>
        <div><dt>정답</dt><dd>{correct}</dd></div>
        <div><dt>오답</dt><dd>{mistakes.length}</dd></div>
      </dl>
      {mistakes.length > 0 && (
        <Link href={`/today/${track}/mistakes`} className="secondary link-button">오답 {mistakes.length}개 보기<Icon name="next" /></Link>
      )}
      <p className="note">
        {WRONG[track]} 문제는 오답이에요. 같은 문제를 여러 번 풀면 오늘 처음 푼 결과로 세요.
      </p>
    </Screen>
  );
}

function Ring({ correct, done }: { correct: number; done: number }) {
  const percent = done ? Math.round((correct / done) * 100) : 0;
  return (
    <div className="ring-chart" role="img" aria-label={done ? `정답률 ${percent}퍼센트` : "아직 푼 문제가 없어요"}>
      <svg viewBox="0 0 120 120" aria-hidden="true">
        <circle cx="60" cy="60" r="52" />
        {percent > 0 && <circle className="filled" cx="60" cy="60" r="52" pathLength={100} strokeDasharray={`${percent} 100`} />}
      </svg>
      <div aria-hidden="true">{done ? <><b>{percent}%</b><span>정답률</span></> : <span>아직 푼 문제가<br />없어요</span>}</div>
    </div>
  );
}

/** 오늘 틀린 문제 목록 */
export function MistakesScreen({ track }: { track: Track }) {
  const { result, failed, reload } = useResult(track);
  const back = `/today/${track}`;
  const title = `오늘 ${TRACKS[track].label} 오답`;
  if (!result) return <Waiting title={title} back={back} failed={failed} onRetry={reload} />;
  return (
    <Screen title={title} back={back} settings={null} action={null}>
      {failed && <Offline onRetry={reload} />}
      <h2 className="result-title">{title} {result.mistakes.length}개</h2>
      {result.mistakes.length === 0 && <p className="note">오늘 틀린 문제가 없어요.</p>}
      <ul className="mistakes">{result.mistakes.map((m) => <Mistake key={m.id} mistake={m} />)}</ul>
    </Screen>
  );
}

const Mistake = ({ mistake: { prompt, image, answers, typed, reason } }: { mistake: Result["mistakes"][number] }) => (
  <li className="panel">
    <small>{REASONS[reason]}</small>
    {image ? <img src={image.src} alt={image.alt} /> : <h3>{prompt}</h3>}
    {typed && <p className="wrong" lang="en"><span lang="ko">내 답</span>{typed}</p>}
    {answers.map((a) => <p key={a} lang="en"><span lang="ko">정답</span>{a}</p>)}
  </li>
);
