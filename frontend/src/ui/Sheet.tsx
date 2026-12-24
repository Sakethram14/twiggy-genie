import { X } from "lucide-react";
import { useEffect, useRef, type ReactNode } from "react";

interface Props {
  title: string;
  onClose: () => void;
  children: ReactNode;
}

/** A bottom sheet on phones and a centred window on larger screens. <dialog> gives focus trapping and Escape. */
export function Sheet({ title, onClose, children }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => dialog.current?.showModal(), []);
  return (
    <dialog
      ref={dialog}
      aria-label={title}
      onClose={onClose}
      onClick={(event) => event.target === dialog.current && dialog.current.close()}
      className="bg-page text-ink m-0 mt-auto max-h-[92dvh] w-full max-w-none overflow-y-auto rounded-t-3xl sm:m-auto sm:max-w-lg sm:rounded-3xl"
    >
      <div className="bg-page sticky top-0 z-10 flex items-center justify-between px-5 pt-4 pb-2">
        <h1 className="text-xl font-bold">{title}</h1>
        <button className="icon-btn -mr-2" aria-label="Close" onClick={() => dialog.current?.close()}>
          <X size={22} />
        </button>
      </div>
      <div className="px-5 pt-1 pb-[max(1.5rem,env(safe-area-inset-bottom))]">{children}</div>
    </dialog>
  );
}
