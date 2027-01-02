"use client";

import Link from "next/link";
import { useResult } from "@/data/api";
import type { Result, Track } from "@/domain/types";
import { Icon } from "./icons";
import { Offline, Screen, Waiting } from "./Screen";
import { TRACKS } from "./tracks";

/** 한 탭의 오늘 정답률 */
export function ResultScreen({ track }: { track: Track }) {
  const { result, failed, reload } = useResult(track);
  const { label, href } = TRACKS[track];
  const title = `오늘의 ${label}`;
  if (!result) return <Waiting title={title} back="/" failed={failed} onRetry={reload} />;

  const { done, target, correct, mistakes } = result;
  const graded = correct + mistakes.length;
  return (
    <Screen title={title} back="/" settings={null}
      action={<Link href={href} className="primary link-button">{done ? "이어서 학습하기" : "학습 시작하기"}</Link>}>
      {failed && <Offline onRetry={reload} />}
      <h2 className="result-title">{title}</h2>
      <Ring correct={correct} done={graded} />
      <dl className="tally">
        <div><dt>푼 문제</dt><dd>{done} / {target}</dd></div>
        <div><dt>정답</dt><dd>{correct}</dd></div>
        <div><dt>오답</dt><dd>{mistakes.length}</dd></div>
      </dl>
      {mistakes.length > 0 && (
        <Link href={`/today/${track}/mistakes`} className="secondary link-button">오답 {mistakes.length}개 보기<Icon name="next" /></Link>
      )}
      <p className="note">
        틀리게 쓰거나 비워 둔 문제는 오답이에요. 같은 문제를 여러 번 풀면 오늘 처음 푼 결과로 세요.
        {done > graded && ` 채점하지 않은 ${done - graded}문제는 정답률에서 빠져요.`}
      </p>
    </Screen>
  );
}

function Ring({ correct, done }: { correct: number; done: number }) {
  const percent = done ? Math.round((correct / done) * 100) : 0;
  return (
    <div className="ring-chart" role="img" aria-label={done ? `정답률 ${percent}퍼센트` : "아직 채점한 문제가 없어요"}>
      <svg viewBox="0 0 120 120" aria-hidden="true">
        <circle cx="60" cy="60" r="52" />
        {percent > 0 && <circle className="filled" cx="60" cy="60" r="52" pathLength={100} strokeDasharray={`${percent} 100`} />}
      </svg>
      <div aria-hidden="true">{done ? <><b>{percent}%</b><span>정답률</span></> : <span>아직 채점한<br />문제가 없어요</span>}</div>
    </div>
  );
}

/** 오늘 틀린 문제 목록 */
export function MistakesScreen({ track }: { track: Track }) {
  const { result, failed, reload } = useResult(track);
  const back = `/today/${track}`;
  const title = `오늘의 ${TRACKS[track].label} 오답`;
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

const Mistake = ({ mistake: { prompt, image, answers, typed, corrected, note } }: { mistake: Result["mistakes"][number] }) => (
  <li className="panel">
    {image ? <img src={image.src} alt={image.alt} /> : <h3>{prompt}</h3>}
    {typed && <p className="wrong" lang="en"><span lang="ko">내 답</span>{typed}</p>}
    {corrected && <p lang="en"><span lang="ko">고침</span>{corrected}</p>}
    <div className="right" lang="en">
      <span lang="ko">정답</span>
      {answers.length > 1 ? <ul>{answers.map((a) => <li key={a}>{a}</li>)}</ul> : answers[0]}
    </div>
    {note && <p className="note">{note}</p>}
  </li>
);
