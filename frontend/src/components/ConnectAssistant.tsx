import { Check, Copy } from "lucide-react";
import { useState } from "react";
import { api, errorText } from "../lib/api";
import { useTwiggy } from "../lib/app";

/** Issues a separate token, so another assistant can use this account over MCP. */
export function ConnectAssistant() {
  const { token } = useTwiggy();
  const [mcpToken, setMcpToken] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const url = `${location.origin}/mcp`;
  const create = async () => {
    setError(null);
    try {
      setMcpToken((await api<{ token: string }>(token, "POST", "/auth/mcp-token")).token);
    } catch (problem) {
      setError(errorText(problem));
    }
  };
  const header = `Authorization: Bearer ${mcpToken}`;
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
          <Copyable name="Your token, shown only once" text={mcpToken} />
          <Copyable name="Claude Code" text={`claude mcp add --transport http twiggy ${url} --header "${header}"`} />
          <Copyable name="Cursor and other apps" text={config} />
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

export function Copyable({ name, text }: { name: string; text: string }) {
  const [copied, setCopied] = useState(false);
  const copy = () =>
    void navigator.clipboard.writeText(text).then(
      () => setCopied(true),
      () => setCopied(false), // no clipboard permission: the text is selectable
    );
  return (
    <div>
      <div className="mb-1.5 flex items-center justify-between gap-3">
        <span className="font-semibold">{name}</span>
        <button className="link inline-flex items-center gap-1.5" onClick={copy}>
          {copied ? <Check size={16} aria-hidden="true" /> : <Copy size={16} aria-hidden="true" />}
          {copied ? "Copied" : "Copy"}
        </button>
      </div>
      <pre className="bg-page border-line overflow-x-auto rounded-xl border p-3 text-sm select-all">{text}</pre>
    </div>
  );
}
