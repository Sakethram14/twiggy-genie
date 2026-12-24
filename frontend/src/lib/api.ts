export class ApiError extends Error {
  constructor(
    public code: string,
    message: string,
    public status: number,
  ) {
    super(message);
  }
}

/** Told when the server no longer accepts our token, so the app can go back to the start page. */
export const session = { expired: () => {} };

async function send(token: string | null, method: string, path: string, body?: unknown, signal?: AbortSignal) {
  const headers: Record<string, string> = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  let response: Response;
  try {
    response = await fetch(`/api${path}`, { method, headers, body: JSON.stringify(body), signal });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new ApiError("OFFLINE", "Can't reach Twiggy. Check your connection and try again.", 0);
  }
  if (!response.ok) {
    const problem = (await response.json().catch(() => null))?.error;
    if (response.status === 401 && token) session.expired();
    throw new ApiError(problem?.code ?? "UNKNOWN", problem?.message ?? "Something went wrong. Try again.", response.status);
  }
  return response;
}

export async function api<T>(token: string | null, method: string, path: string, body?: unknown): Promise<T> {
  const response = await send(token, method, path, body);
  return response.status === 204 ? (undefined as T) : response.json();
}

/**
 * Read a server-sent event stream. EventSource is not used because it cannot send an
 * Authorization header or a POST body.
 */
export async function stream(
  token: string,
  method: string,
  path: string,
  body: unknown,
  onEvent: (name: string, data: never) => void,
  signal?: AbortSignal,
) {
  const response = await send(token, method, path, body, signal);
  if (!response.body) return;
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) return;
    buffer += value;
    const blocks = buffer.split("\n\n");
    buffer = blocks.pop() ?? "";
    for (const block of blocks) {
      const name = /^event: (.*)$/m.exec(block)?.[1];
      const data = /^data: (.*)$/m.exec(block)?.[1];
      if (name && data) onEvent(name, JSON.parse(data) as never);
    }
  }
}

export const rupees = (amount: number) =>
  `₹${amount.toLocaleString("en-IN", { minimumFractionDigits: Number.isInteger(amount) ? 0 : 2 })}`;

export const label = (code: string) => code.replaceAll("_", " ").toLowerCase();

/** localStorage throws in some private windows. Forgetting is better than a blank page. */
export const storage = {
  get(key: string): string | null {
    try {
      return localStorage.getItem(key);
    } catch {
      return null;
    }
  },
  set(key: string, value: string | null) {
    try {
      if (value === null) localStorage.removeItem(key);
      else localStorage.setItem(key, value);
    } catch {
      // Not remembered. The session still works until the tab is closed.
    }
  },
};

export const errorText = (error: unknown) => (error instanceof Error ? error.message : "Something went wrong.");
