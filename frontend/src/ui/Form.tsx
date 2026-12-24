import { useState, type ComponentProps, type FormEvent, type ReactNode } from "react";
import { errorText } from "../lib/api";

/** A labelled input. Uncontrolled: the form reads it when it is sent. */
export function Field({ label, hint, ...input }: { label: string; hint?: string } & ComponentProps<"input">) {
  return (
    <label className="block">
      <span className="mb-1.5 block font-semibold">{label}</span>
      <input className="field" {...input} />
      {hint && <span className="text-muted mt-1 block text-sm">{hint}</span>}
    </label>
  );
}

interface FormProps {
  submit: string;
  children?: ReactNode;
  onSubmit: (form: FormData) => Promise<void>;
}

/** Handles waiting, double submits and errors the same way everywhere. */
export function Form({ submit, children, onSubmit }: FormProps) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const send = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError(null);
    try {
      await onSubmit(form);
    } catch (problem) {
      setError(errorText(problem));
    } finally {
      setBusy(false);
    }
  };
  return (
    <form onSubmit={(event) => void send(event)} className="grid gap-5">
      {children}
      {error && (
        <p role="alert" className="bg-chilli-soft text-chilli rounded-xl px-3.5 py-2.5 font-medium">
          {error}
        </p>
      )}
      <button className="btn py-3" disabled={busy}>
        {busy ? "One moment" : submit}
      </button>
    </form>
  );
}
