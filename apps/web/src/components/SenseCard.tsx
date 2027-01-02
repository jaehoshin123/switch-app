import type { ReactNode } from "react";
import type { Sense } from "@/domain/types";
import { Favorite } from "./Screen";

export const SenseCard = ({ sense, tag, onFavorite }: { sense: Sense; tag: ReactNode; onFavorite: () => void }) => (
  <article className="card learn-card">
    {tag}
    <Favorite on={sense.favorite} onToggle={onFavorite} />
    <div className="verb">
      <h2 lang="en">{sense.verb}</h2>
      <p className="meaning">{sense.meaning}</p>
      <p className="note">{sense.usage}</p>
    </div>
    <ul className="examples">
      {sense.examples.map((x) => (
        <li key={x.en}><b lang="en">{x.en}</b><span>{x.ko}</span></li>
      ))}
    </ul>
    <p className="note">{sense.separable ? "목적어를 가운데 넣을 수 있어요." : "떼지 않고 붙여서 써요."}</p>
  </article>
);
