import { Check, ChevronRight, LoaderCircle, X } from "lucide-react";
import type { Message, ToolEvent, TurnSummary } from "../lib/types";

const DOING: Record<string, string> = {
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

const answeredBy = ({ engine, model, fell_back }: TurnSummary) =>
  engine === "llm"
    ? `Decided by ${model}`
    : fell_back
      ? `${model} did not answer, so the built-in rules engine did`
      : "Answered by the built-in rules engine";

/** Every line is a real MCP call, reported by the server while it happens, with its real input and output. */
export function Steps({ message, live }: { message: Message; live: boolean }) {
  const { tools, summary } = message;
  if (live && !summary) {
    return (
      <ul className="text-muted grid gap-1" aria-live="polite">
        {tools.map((t) => (
          <Line key={t.id} step={t} />
        ))}
        {tools.every((t) => t.end) && !message.text && (
          <li className="flex items-center gap-2">
            <LoaderCircle size={16} className="text-brinjal animate-spin" aria-hidden="true" />
            Thinking
          </li>
        )}
      </ul>
    );
  }
  if (!summary || !tools.length) return null;
  return (
    <details className="text-muted group text-[0.95rem]">
      <summary className="hover:text-brinjal flex w-fit list-none items-center gap-1 [&::-webkit-details-marker]:hidden">
        <ChevronRight size={16} className="transition-transform group-open:rotate-90" aria-hidden="true" />
        {tools.length === 1 ? "1 step" : `${tools.length} steps`} in {duration(summary.ms)}
      </summary>
      <ol className="border-line mt-2 ml-2 grid gap-2 border-l-2 pl-4">
        {tools.map((t) => (
          <li key={t.id}>
            {t.args ? (
              <details>
                <summary className="list-none [&::-webkit-details-marker]:hidden">
                  <Line step={t} as="span" />
                </summary>
                <pre className="bg-page border-line mt-1.5 max-h-64 overflow-auto rounded-xl border p-3 text-xs whitespace-pre-wrap">
                  {JSON.stringify({ input: t.args, output: t.end?.result }, null, 2)}
                </pre>
              </details>
            ) : (
              <Line step={t} as="span" />
            )}
          </li>
        ))}
        <li>{answeredBy(summary)}</li>
      </ol>
    </details>
  );
}

function Line({ step, as: Tag = "li" }: { step: ToolEvent; as?: "li" | "span" }) {
  const { end } = step;
  return (
    <Tag className="flex flex-wrap items-center gap-x-2">
      {!end && <LoaderCircle size={16} className="text-brinjal animate-spin" aria-hidden="true" />}
      {end?.ok && <Check size={16} className="text-leaf" aria-hidden="true" />}
      {end && !end.ok && <X size={16} className="text-chilli" aria-hidden="true" />}
      <span className="text-ink">{DOING[step.tool] ?? step.tool}</span>
      <code className="text-xs">{step.tool}</code>
      {end && <span className="figures text-xs">{end.ok ? duration(end.ms) : "refused"}</span>}
    </Tag>
  );
}
