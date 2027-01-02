"use client";

import Link from "next/link";
import { useRef, type ReactNode } from "react";
import { Icon } from "./icons";

interface Props {
  title: string;
  /** 뒤로 갈 주소. 없으면 뒤로 버튼을 감춘다. */
  back?: string;
  /** 뒤로 버튼에 함께 쓸 말 */
  backLabel?: string;
  /** 없으면 설정 버튼을 감춘다. */
  settings: ReactNode;
  action: ReactNode;
  children: ReactNode;
}

/** 모든 탭이 함께 쓰는 틀: 로고, 스크롤되는 본문, 고정된 버튼 영역, 설정 창 */
export function Screen({ title, back, backLabel, settings, action, children }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  return (
    <>
      <header className="top">
        {back && <Link href={back} className={`back-button${backLabel ? "" : " icon-button"}`} aria-label={backLabel ?? "뒤로"}><Icon name="back" />{backLabel}</Link>}
        <Link href="/" className="brand" aria-label="Switch 홈으로">Switch</Link>
        {/* 화면에는 보이지 않고 화면 낭독기에만 읽힌다. 지금 위치는 하단 탭이 알려 준다. */}
        <h1 className="sr-only">{title}</h1>
        {settings && (
          <button className="icon-button settings-button" type="button" aria-label="필터와 설정" onClick={() => dialog.current?.showModal()}>
            <Icon name="sliders" />
          </button>
        )}
      </header>
      <main>{children}</main>
      <div className="actions">{action}</div>
      <dialog ref={dialog} className="sheet" aria-label="필터와 설정" onClick={(e) => e.target === dialog.current && dialog.current.close()}>
        <div className="sheet-body">
          <div className="sheet-head">
            <h2>필터와 설정</h2>
            <button className="icon-button" type="button" aria-label="닫기" onClick={() => dialog.current?.close()}>
              <Icon name="close" />
            </button>
          </div>
          {settings}
        </div>
      </dialog>
    </>
  );
}

export function Favorite({ on, onToggle }: { on: boolean; onToggle: () => void }) {
  return (
    <button className="icon-button favorite" type="button" aria-label="즐겨찾기" aria-pressed={on} onClick={onToggle}>
      <Icon name="star" filled={on} />
    </button>
  );
}

/** 아직 받은 데이터가 없을 때 */
export function Waiting({ title, back, failed, onRetry }: { title: string; back?: string; failed: boolean; onRetry: () => void }) {
  return (
    <Screen title={title} back={back} settings={null} action={null}>
      {failed ? (
        <div className="card empty">
          <p>서버에 연결하지 못했어요.</p>
          <button type="button" className="text-button" onClick={onRetry}>다시 시도</button>
        </div>
      ) : (
        <div className="card" aria-busy="true" />
      )}
    </Screen>
  );
}

/** 화면은 있지만 방금 요청이 실패했을 때 */
export const Offline = ({ onRetry }: { onRetry: () => void }) => (
  <p className="offline" role="alert">
    서버에 연결하지 못했어요. 방금 한 동작이 저장되지 않았을 수 있어요.
    <button type="button" className="text-button" onClick={onRetry}>다시 연결</button>
  </p>
);
