import { useEffect, useRef, useState, type FormEvent } from "react";
import { label, rupees } from "../api";
import type { Limits, Message, Option, Order, Profile } from "../types";
import { Options } from "./Options";
import { OrderTracker } from "./OrderTracker";
import { activity, ToolTrace } from "./ToolTrace";

interface Props {
  messages: Message[];
  limits: Limits;
  profile: Profile;
  orders: Order[];
  busy: boolean;
  awaitingYes: boolean;
  onSay: (text: string) => void;
  onCancelOrder: (id: string) => Promise<void>;
}

const STARTERS = [
  "Something spicy under ₹300, in 30 minutes",
  "Order lunch for two under ₹600",
  "300 ke andar kuch mild dikhao",
  "What do you have that is dairy free?",
];

export function Chat(props: Props) {
  const { messages, limits, busy, awaitingYes, onSay } = props;
  const [draft, setDraft] = useState("");
  const end = useRef<HTMLDivElement>(null);
  const last = messages.at(-1);

  useEffect(() => {
    end.current?.scrollIntoView({ block: "end" });
  }, [messages.length, last?.text, last?.tools.length, last?.options, awaitingYes, busy]);

  const submit = (event: FormEvent) => {
    event.preventDefault();
    const text = draft.trim();
    if (!text || busy) return;
    setDraft("");
    onSay(text);
  };

  return (
    <section aria-label="Conversation with Genie" className="flex min-h-0 flex-1 flex-col">
      <div className="min-h-0 flex-1 overflow-y-auto">
        <div role="log" className="mx-auto grid max-w-2xl gap-5 px-4 py-6">
          {messages.length === 0 && <Start onSay={onSay} city={props.profile.city} />}
          {messages.map((m, i) => (
            <Bubble key={m.id} message={m} live={busy && i === messages.length - 1} {...props} />
          ))}
          {awaitingYes && !busy && (
            <div className="flex flex-wrap gap-2">
              <button className="btn" onClick={() => onSay("Yes, place the order")}>
                Yes, place the order
              </button>
              <button className="btn-quiet" onClick={() => onSay("No")}>
                Not yet
              </button>
            </div>
          )}
          <div ref={end} />
        </div>
      </div>
      <form onSubmit={submit} className="border-line bg-paper border-t px-4 pt-3 pb-[max(0.75rem,env(safe-area-inset-bottom))]">
        <div className="mx-auto max-w-2xl">
          <Limitations limits={limits} disabled={busy} onClear={() => onSay("Clear the limits")} />
          <div className="flex gap-2">
            <input
              className="field flex-1"
              aria-label="Message Genie"
              placeholder="What do you feel like eating?"
              maxLength={1000}
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
            />
            <button className="btn" disabled={busy || !draft.trim()}>
              Send
            </button>
          </div>
        </div>
      </form>
    </section>
  );
}

function Start({ onSay, city }: { onSay: (text: string) => void; city: string }) {
  return (
    <div className="pt-[8vh]">
      <h1 className="narrow text-3xl leading-tight font-semibold sm:text-4xl">What do you feel like eating?</h1>
      <p className="text-muted mt-2">Say it your way, in English or Hinglish. Genie looks through 20 restaurants in {city}.</p>
      <ul className="mt-6 grid justify-items-start gap-2">
        {STARTERS.map((text) => (
          <li key={text}>
            <button className="btn-quiet text-left" onClick={() => onSay(text)}>
              {text}
            </button>
          </li>
        ))}
      </ul>
      <p className="text-muted mt-8 max-w-lg text-sm">
        Genie may pass your messages, city, diet, allergies and budget to Google’s Gemini, which can use them to improve
        its products. Your saved address is not sent.
      </p>
    </div>
  );
}

function Bubble({ message: m, live, ...props }: Props & { message: Message; live: boolean }) {
  if (m.role === "user") {
    return (
      <p className="bg-brinjal max-w-[85%] justify-self-end rounded-2xl rounded-br-sm px-4 py-2 whitespace-pre-wrap text-white">
        {m.text}
      </p>
    );
  }
  const running = m.tools.find((t) => !t.end);
  const order = props.orders.find((o) => o.order_id === m.orderId);
  // The rules engine lists its options as numbered lines. Put the cards where that list was.
  const [intro = "", outro = ""] = m.options ? m.text.split(/(?:^\d\. .*\n?)+/m) : [m.text];
  return (
    <div className="min-w-0">
      {intro && <p className={`whitespace-pre-wrap ${m.failed ? "text-chilli" : ""}`}>{intro.trim()}</p>}
      {live && !m.summary && <p className="text-muted working">{activity(running?.tool)}</p>}
      {m.options && (
        <Options
          options={m.options}
          limits={props.limits}
          profile={props.profile}
          disabled={props.busy}
          onAdd={(o: Option) => props.onSay(`Add ${o.name} from ${o.restaurant} (${o.dish_id})`)}
        />
      )}
      {outro && <p className="mt-3 whitespace-pre-wrap">{outro.trim()}</p>}
      {order && (
        <div className="mt-3 max-w-sm">
          <OrderTracker order={order} onCancel={props.onCancelOrder} />
        </div>
      )}
      <ToolTrace message={m} />
    </div>
  );
}

/** The limits Genie picked up from the conversation, so a misreading is visible at once. */
function Limitations({ limits, disabled, onClear }: { limits: Limits; disabled: boolean; onClear: () => void }) {
  const parts = [
    limits.max_total && `up to ${rupees(limits.max_total)}`,
    limits.max_eta_minutes && `within ${limits.max_eta_minutes} min`,
    limits.diet && `${label(limits.diet)} only`,
    limits.avoid_allergens?.length && `no ${limits.avoid_allergens.map(label).join(" or ")}`,
  ].filter(Boolean);
  if (!parts.length) return null;
  return (
    <p className="text-muted mb-2 leading-snug">
      <span className="text-ink font-semibold">Limits for this order:</span> {parts.join(", ")}{" "}
      {(limits.max_total || limits.max_eta_minutes) && (
        <button type="button" className="link" disabled={disabled} onClick={onClear}>
          Clear
        </button>
      )}
    </p>
  );
}
