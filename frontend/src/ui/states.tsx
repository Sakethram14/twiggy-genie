import type { ReactNode } from "react";
import { DishArt } from "../art/DishArt";

/** What a page shows when loading it failed. */
export function Problem({ text, onRetry }: { text: string; onRetry: () => void }) {
  return (
    <div role="alert" className="card grid justify-items-start gap-3 p-5">
      <p className="font-medium">{text}</p>
      <button className="btn" onClick={onRetry}>
        Try again
      </button>
    </div>
  );
}

/** An empty page says what belongs there and offers the way to fill it. */
export function Empty({ art, title, children }: { art: string; title: string; children: ReactNode }) {
  return (
    <div className="grid justify-items-center gap-3 px-6 py-14 text-center">
      <DishArt name={art} className="size-32 opacity-90" />
      <h2 className="text-xl font-bold">{title}</h2>
      <div className="text-muted grid max-w-sm justify-items-center gap-4">{children}</div>
    </div>
  );
}
