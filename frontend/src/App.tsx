import { useCallback, useEffect, useState } from "react";
import { api, ApiError, errorText } from "./api";
import { Welcome } from "./components/Welcome";
import { Workspace } from "./components/Workspace";
import type { Me } from "./types";

const TOKEN_KEY = "twiggy-token";

export function App() {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem(TOKEN_KEY));
  const [me, setMe] = useState<Me | null>(null);
  const [problem, setProblem] = useState<string | null>(null);

  const signIn = useCallback((value: string) => {
    localStorage.setItem(TOKEN_KEY, value);
    setProblem(null);
    setToken(value);
  }, []);

  const signOut = useCallback(() => {
    if (token) void api(token, "POST", "/auth/logout").catch(() => undefined);
    localStorage.removeItem(TOKEN_KEY);
    setToken(null);
    setMe(null);
  }, [token]);

  const refresh = useCallback(async () => {
    try {
      setMe(await api<Me>(token, "GET", "/me"));
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        localStorage.removeItem(TOKEN_KEY);
        setToken(null);
      } else {
        setProblem(errorText(error));
      }
    }
  }, [token]);

  useEffect(() => {
    if (!token) return;
    // eslint-disable-next-line react-hooks/set-state-in-effect -- loads the user after sign-in
    void refresh();
  }, [token, refresh]);

  if (!token) return <Welcome onSignIn={signIn} />;
  if (me) return <Workspace key={token} token={token} me={me} onProfileSaved={refresh} onSignOut={signOut} />;
  return (
    <main className="grid h-full place-content-center gap-3 p-6 text-center">
      {problem ? (
        <>
          <p>{problem}</p>
          <button className="btn" onClick={() => void refresh()}>
            Try again
          </button>
        </>
      ) : (
        <p className="text-muted working">Opening Twiggy</p>
      )}
    </main>
  );
}
