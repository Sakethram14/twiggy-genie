import type { ReactNode } from "react";

/** The scrolling frame every page except the chat uses. "relative" keeps text hidden for screen readers inside it:
 *  without it those labels stretch the document, and the whole app scrolls away on a phone. */
export function Page({ title, action, children }: { title?: string; action?: ReactNode; children: ReactNode }) {
  return (
    <div className="relative min-h-0 flex-1 overflow-y-auto">
      <div className="mx-auto max-w-5xl px-4 pt-6 pb-24 sm:px-6 lg:pt-8">
        {title && (
          <header className="mb-5 flex flex-wrap items-center justify-between gap-3">
            <h1 className="text-3xl font-bold">{title}</h1>
            {action}
          </header>
        )}
        {children}
      </div>
    </div>
  );
}
