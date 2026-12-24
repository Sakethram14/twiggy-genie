import type { Message, TurnSummary } from "../types";

const LABELS: Record<string, string> = {
  search_restaurants: "Searching restaurants",
  get_menu: "Reading the menu",
  add_to_cart: "Updating your cart",
  view_cart: "Checking your cart",
  preview_order: "Checking diet, allergens, budget and total",
  place_order: "Placing your order",
  track_order: "Checking your order",
  cancel_order: "Cancelling your order",
};

const duration = (ms: number) => (ms < 1000 ? `${ms} ms` : `${(ms / 1000).toFixed(1)} s`);

export const activity = (tool: string | undefined) => (tool && LABELS[tool]) ?? "Thinking";

const answeredBy = ({ engine, model, fell_back }: TurnSummary) =>
  engine === "llm"
    ? `Model: ${model}`
    : fell_back
      ? `${model} did not answer, so the built-in rules engine did`
      : "Answered by the built-in rules engine";

/** Every line here is a real MCP call reported by the server, with its real input and output. */
export function ToolTrace({ message }: { message: Message }) {
  const { tools, summary } = message;
  if (!summary || !tools.length) return null;
  return (
    <details className="text-muted mt-2 text-[0.95rem]">
      <summary className="hover:text-ink w-fit">
        {tools.length === 1 ? "1 step" : `${tools.length} steps`} in {duration(summary.ms)}
      </summary>
      <ol className="border-line mt-2 grid gap-2 border-l-2 pl-4">
        {tools.map((t) => (
          <li key={t.id}>
            <details>
              <summary>
                <span className="text-ink">{activity(t.tool)}</span> <code>{t.tool}</code>{" "}
                {t.end && (t.end.ok ? duration(t.end.ms) : <span className="text-chilli">refused</span>)}
              </summary>
              <pre className="bg-steel mt-1 max-h-56 overflow-auto rounded-md p-3 text-sm whitespace-pre-wrap">
                {JSON.stringify({ input: t.args, output: t.end?.result }, null, 2)}
              </pre>
            </details>
          </li>
        ))}
      </ol>
      <p className="mt-2">{answeredBy(summary)}</p>
    </details>
  );
}
