import { useState } from "react";
import { api, errorText } from "../api";

/** Issues a separate token, so another assistant can use this account over MCP. */
export function ConnectAssistant({ token }: { token: string }) {
  const [mcpToken, setMcpToken] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const url = `${location.origin}/mcp`;
  const create = async () => {
    try {
      setMcpToken((await api<{ token: string }>(token, "POST", "/auth/mcp-token")).token);
    } catch (problem) {
      setError(errorText(problem));
    }
  };
  const config = JSON.stringify(
    { mcpServers: { twiggy: { type: "http", url, headers: { Authorization: `Bearer ${mcpToken}` } } } },
    null,
    2,
  );
  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-4">
      <p>
        Any assistant that speaks MCP over HTTP and can send a header can order for you. The same diet, allergy and
        confirmation rules apply, because they live on the server.
      </p>
      <Copyable name="Server address" text={url} />
      {mcpToken ? (
        <>
          <Copyable name="Your token. It is shown only once" text={mcpToken} />
          <Copyable name="Or paste this configuration" text={config} />
        </>
      ) : (
        <button className="btn justify-self-start" onClick={() => void create()}>
          Create a token
        </button>
      )}
      {error && (
        <p role="alert" className="text-chilli">
          {error}
        </p>
      )}
    </div>
  );
}

function Copyable({ name, text }: { name: string; text: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <div>
      <div className="mb-1 flex items-baseline justify-between gap-3">
        <span className="font-semibold">{name}</span>
        <button className="link" onClick={() => void navigator.clipboard.writeText(text).then(() => setCopied(true))}>
          {copied ? "Copied" : "Copy"}
        </button>
      </div>
      <pre className="bg-paper border-line overflow-x-auto rounded-lg border p-3 text-sm">{text}</pre>
    </div>
  );
}
