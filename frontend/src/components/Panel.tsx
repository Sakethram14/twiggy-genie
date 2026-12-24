import { useEffect, useRef, type ReactNode } from "react";

/** A side sheet built on <dialog>, which gives focus trapping and Escape for free. */
export function Panel({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => dialog.current?.showModal(), []);
  return (
    <dialog
      ref={dialog}
      aria-label={title}
      onClose={onClose}
      onClick={(event) => event.target === dialog.current && dialog.current.close()}
      className="bg-steel text-ink m-0 ml-auto h-dvh max-h-none w-full max-w-md overflow-y-auto"
    >
      <div className="grid grid-cols-[minmax(0,1fr)] gap-4 p-5">
        <div className="flex items-center justify-between">
          <h1 className="text-xl font-bold">{title}</h1>
          <button className="btn-quiet px-3 py-1" onClick={() => dialog.current?.close()}>
            Close
          </button>
        </div>
        {children}
      </div>
    </dialog>
  );
}
