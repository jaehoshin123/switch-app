"use client";

import { useRef, type ReactNode } from "react";
import { Icon } from "./icons";

interface Props {
  title: string;
  tabs?: ReactNode;
  settings: ReactNode;
  action: ReactNode;
  children: ReactNode;
}

/** 모든 탭이 함께 쓰는 틀: 제목, 스크롤되는 본문, 고정된 버튼 영역, 설정 창 */
export function Screen({ title, tabs, settings, action, children }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  return (
    <>
      <header className="top">
        <div className="brand">Switch</div>
        <button className="icon-button settings-button" type="button" aria-label="필터와 설정" onClick={() => dialog.current?.showModal()}>
          <Icon name="sliders" />
        </button>
        <h1>{title}</h1>
        {tabs}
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
