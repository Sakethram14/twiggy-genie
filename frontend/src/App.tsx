import { useCallback, useEffect, useState } from "react";
import { api, ApiError, errorText, session, storage } from "./lib/api";
import { navigate } from "./lib/router";
import type { Me } from "./lib/types";
import { Landing } from "./pages/Landing";
import { SignedIn } from "./SignedIn";
import { Logo } from "./ui/Marks";
import { Problem } from "./ui/states";

const TOKEN = "twiggy-token";

export function App() {
  const [token, setToken] = useState<string | null>(() => storage.get(TOKEN));
  const [me, setMe] = useState<Me | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  /** What a visitor typed on the start page, sent to Genie once they are in. */
  const [firstWords, setFirstWords] = useState("");

  const signIn = useCallback((value: string, words = "") => {
    storage.set(TOKEN, value);
    setFirstWords(words);
    setProblem(null);
    setMe(null);
    setToken(value);
  }, []);

  const forget = useCallback(() => {
    storage.set(TOKEN, null);
    setToken(null);
    setMe(null);
    navigate("/");
  }, []);

  const signOut = useCallback(() => {
    if (token) void api(token, "POST", "/auth/logout").catch(() => undefined);
    forget();
  }, [token, forget]);

  const refresh = useCallback(async () => {
    try {
      setMe(await api<Me>(token, "GET", "/me"));
      setProblem(null);
    } catch (error) {
      if (!(error instanceof ApiError && error.status === 401)) setProblem(errorText(error));
    }
  }, [token]);

  useEffect(() => {
    session.expired = forget;
  }, [forget]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- loads the user after sign-in
    if (token) void refresh();
  }, [token, refresh]);

  if (!token) return <Landing onSignIn={signIn} />;
  if (me)
    return (
      <SignedIn key={token} token={token} me={me} firstWords={firstWords} refreshMe={refresh} signIn={signIn} signOut={signOut} />
    );
  return (
    <main className="grid h-full place-content-center justify-items-center gap-6 p-6">
      <Logo />
      {problem ? <Problem text={problem} onRetry={() => void refresh()} /> : <p className="text-muted animate-pulse">Opening Twiggy</p>}
    </main>
  );
}
