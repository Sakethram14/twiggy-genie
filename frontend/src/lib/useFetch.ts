import { useCallback, useEffect, useState } from "react";
import { api, errorText } from "./api";

interface Loaded<T> {
  path: string;
  data?: T;
  error?: string;
}

/** Load one thing from the API and reload it when `path` changes. The old data stays visible meanwhile. */
export function useFetch<T>(token: string, path: string) {
  const [state, setState] = useState<Loaded<T>>({ path });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let current = true; // answers to an older request are dropped
    api<T>(token, "GET", path)
      .then((data) => current && setState({ path, data }))
      .catch((error: unknown) => current && setState({ path, error: errorText(error) }));
    return () => {
      current = false;
    };
  }, [token, path, attempt]);
  const retry = useCallback(() => setAttempt((n) => n + 1), []);
  return { data: state.data, error: state.error, loading: state.path !== path || (!state.data && !state.error), retry };
}
