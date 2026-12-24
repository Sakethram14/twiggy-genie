import { useState, type FormEvent, type ReactNode } from "react";
import { api, errorText } from "../api";
import { NEW_PROFILE, ProfileForm } from "./ProfileForm";

type Mode = "guest" | "signup" | "login";
const MODES: { mode: Mode; name: string }[] = [
  { mode: "guest", name: "Try it now" },
  { mode: "signup", name: "Create account" },
  { mode: "login", name: "Log in" },
];

export function Welcome({ onSignIn }: { onSignIn: (token: string) => void }) {
  const [mode, setMode] = useState<Mode>("guest");

  const enter = async (path: string, body: unknown) =>
    onSignIn((await api<{ token: string }>(null, "POST", path, body)).token);

  return (
    <main className="mx-auto grid min-h-full max-w-6xl gap-10 px-5 py-8 lg:grid-cols-[1.15fr_1fr] lg:items-center lg:gap-16 lg:py-12">
      <section>
        <p className="text-brinjal mb-6 text-xl font-bold lg:mb-10">Twiggy Genie</p>
        <h1 className="narrow text-[2.1rem] leading-[1.25] font-semibold tracking-tight sm:text-5xl sm:leading-[1.22]">
          “Order something <Limit>spicy</Limit> <Limit>under ₹300</Limit> that arrives <Limit>in 30 minutes</Limit>,{" "}
          <Limit>no peanuts</Limit>, <Limit>I’m vegetarian</Limit>.”
        </h1>
        <p className="text-muted mt-6 max-w-lg text-lg lg:mt-8">
          Say it the way you would to a friend. Genie understands your preferences, respects every limit you set, and never
          orders without your yes.
        </p>
      </section>
      <section className="bg-paper rounded-2xl p-5 sm:p-7">
        <div role="tablist" aria-label="How to start" className="border-line mb-6 flex gap-5 border-b">
          {MODES.map((m) => (
            <button
              key={m.mode}
              role="tab"
              aria-selected={mode === m.mode}
              onClick={() => setMode(m.mode)}
              className="aria-selected:border-brinjal aria-selected:text-brinjal text-muted -mb-px border-b-2 border-transparent pb-2 font-semibold"
            >
              {m.name}
            </button>
          ))}
        </div>
        {mode === "guest" && (
          <ProfileForm
            key="guest"
            brief
            initial={NEW_PROFILE}
            submitLabel="Start as a guest"
            onSubmit={(profile) => enter("/eval/token", profile)}
          />
        )}
        {mode === "signup" && (
          <ProfileForm
            key="signup"
            initial={NEW_PROFILE}
            submitLabel="Create account"
            onSubmit={(profile, form) =>
              enter("/auth/signup", {
                ...profile,
                name: form.get("name"),
                email: form.get("email"),
                password: form.get("password"),
              })
            }
            before={
              <div className="grid gap-4 sm:grid-cols-2">
                <Field label="Name" name="name" autoComplete="name" maxLength={120} />
                <Field label="Email" name="email" type="email" autoComplete="email" />
                <div className="sm:col-span-2">
                  <Field label="Password, at least 8 characters" name="password" type="password" minLength={8} autoComplete="new-password" />
                </div>
              </div>
            }
          />
        )}
        {mode === "login" && <Login onLogin={(body) => enter("/auth/login", body)} />}
      </section>
    </main>
  );
}

/** Each underlined phrase is a limit the app really enforces. */
function Limit({ children }: { children: ReactNode }) {
  return (
    <span className="decoration-turmeric whitespace-nowrap underline decoration-[0.14em] underline-offset-[0.16em] [text-decoration-skip-ink:none]">
      {children}
    </span>
  );
}

function Login({ onLogin }: { onLogin: (body: object) => Promise<void> }) {
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const body = Object.fromEntries(new FormData(event.currentTarget));
    setBusy(true);
    try {
      await onLogin(body);
    } catch (problem) {
      setError(errorText(problem));
      setBusy(false);
    }
  };
  return (
    <form onSubmit={submit} className="grid gap-4">
      <Field label="Email" name="email" type="email" autoComplete="email" />
      <Field label="Password" name="password" type="password" autoComplete="current-password" />
      {error && (
        <p role="alert" className="text-chilli font-medium">
          {error}
        </p>
      )}
      <button className="btn py-2.5" disabled={busy}>
        Log in
      </button>
    </form>
  );
}

function Field({ label, ...input }: { label: string } & React.ComponentProps<"input">) {
  return (
    <label>
      <span className="mb-1 block font-semibold">{label}</span>
      <input className="field" required {...input} />
    </label>
  );
}
