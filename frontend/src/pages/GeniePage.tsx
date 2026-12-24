import { Mic, MicOff, SendHorizontal, SquarePen, Volume2, VolumeX } from "lucide-react";
import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { ConfirmCard } from "../components/ConfirmCard";
import { DishTile } from "../components/DishTile";
import { OrderTracker } from "../components/OrderTracker";
import { Steps } from "../components/Steps";
import { label, rupees, storage } from "../lib/api";
import { useTwiggy } from "../lib/app";
import type { DishAt, Home, Limits, Message } from "../lib/types";
import { goodFor } from "../lib/meals";
import { useFetch } from "../lib/useFetch";
import { useVoice } from "../lib/useVoice";

const STARTERS = [
  "Something spicy under ₹300, in 30 minutes",
  "Order dinner for two under ₹700",
  "300 ke andar kuch mild dikhao",
  "What do you have that is dairy free?",
];

export function GeniePage() {
  const { genie, notify } = useTwiggy();
  const { messages, busy, loading, awaitingYes, say } = genie;
  const [aloud, setAloud] = useState(() => storage.get("twiggy-aloud") === "yes");
  const end = useRef<HTMLDivElement>(null);
  const last = messages.at(-1);

  const speakRef = useRef<(text: string) => void>(() => undefined);
  const sayAnd = useCallback(
    (text: string, spoken: boolean) => void say(text).then((reply) => spoken && speakRef.current(reply)),
    [say],
  );
  // Someone who talks to Genie gets an answer out loud, whatever the switch says.
  const voice = useVoice(
    useCallback((heard: string) => sayAnd(heard, true), [sayAnd]),
    useCallback((problem: string) => notify(problem, "bad"), [notify]),
  );
  useEffect(() => {
    speakRef.current = voice.speak;
  }, [voice.speak]);

  useEffect(() => {
    if (messages.length) end.current?.scrollIntoView({ block: "end" });
  }, [messages.length, last?.text, last?.tools.length, last?.options, last?.orderId, awaitingYes, busy]);

  const toggleAloud = () => {
    if (aloud) voice.hush();
    storage.set("twiggy-aloud", aloud ? null : "yes");
    setAloud(!aloud);
  };

  return (
    <section aria-label="Conversation with Genie" className="bg-paper flex min-h-0 flex-1 flex-col">
      <header className="border-line flex items-center gap-1 border-b px-4 py-2 sm:px-6">
        <h1 className="mr-auto text-lg font-bold">Genie</h1>
        {voice.canSpeak && (
          <button
            className="icon-btn"
            aria-pressed={aloud}
            aria-label="Read answers aloud"
            title={aloud ? "Stop reading answers aloud" : "Read answers aloud"}
            onClick={toggleAloud}
          >
            {aloud ? <Volume2 size={20} className="text-brinjal" /> : <VolumeX size={20} />}
          </button>
        )}
        {messages.length > 0 && (
          <button className="btn-quiet px-3 py-1.5" disabled={busy} onClick={genie.startOver}>
            <SquarePen size={16} aria-hidden="true" /> New chat
          </button>
        )}
      </header>
      <div key={messages.length ? "chat" : "start"} className="min-h-0 flex-1 overflow-y-auto">
        {loading ? null : messages.length === 0 ? (
          <Start onSay={(text) => sayAnd(text, aloud)} />
        ) : (
          <div role="log" className="mx-auto grid max-w-3xl grid-cols-[minmax(0,1fr)] gap-6 px-4 py-6 sm:px-6">
            {messages.map((m, i) => (
              <Bubble key={m.id} message={m} live={busy && i === messages.length - 1} />
            ))}
            {awaitingYes && !busy && <ConfirmCard />}
            <div ref={end} />
          </div>
        )}
      </div>
      <Composer voice={voice} onSend={(text) => sayAnd(text, aloud)} />
    </section>
  );
}

function Composer({ voice, onSend }: { voice: ReturnType<typeof useVoice>; onSend: (text: string) => void }) {
  const { genie, notify } = useTwiggy();
  const [draft, setDraft] = useState("");
  const submit = (event: FormEvent) => {
    event.preventDefault();
    const text = draft.trim();
    if (!text || genie.busy) return;
    setDraft("");
    onSend(text);
  };
  const toggleMic = () => {
    if (!voice.canListen) notify("This browser can't listen. Voice input works in Chrome, Edge and Safari.", "bad");
    else if (voice.listening) voice.stopListening();
    else voice.listen();
  };
  return (
    <form onSubmit={submit} className="border-line bg-paper border-t px-4 py-3 sm:px-6">
      <div className="mx-auto max-w-3xl">
        <ActiveLimits limits={genie.limits} disabled={genie.busy} onClear={() => onSend("Clear the limits")} />
        <div className="flex items-center gap-2">
          <div className="border-line focus-within:border-brinjal bg-page flex h-13 flex-1 items-center rounded-2xl border pr-1.5 pl-4">
            <input
              className="h-full min-w-0 flex-1 bg-transparent outline-none"
              aria-label="Message Genie"
              placeholder={voice.listening ? "Listening" : "What do you feel like eating?"}
              maxLength={1000}
              enterKeyHint="send"
              autoComplete="off"
              value={voice.listening ? voice.partial : draft}
              readOnly={voice.listening}
              onChange={(e) => setDraft(e.target.value)}
            />
            <button
              type="button"
              className={voice.listening ? "bg-chilli grid size-10 animate-[listen_1.4s_infinite] place-content-center rounded-full text-white" : "icon-btn"}
              aria-label={voice.listening ? "Stop listening" : "Talk to Genie"}
              title={voice.listening ? "Stop listening" : "Talk to Genie"}
              disabled={genie.busy}
              onClick={toggleMic}
            >
              {voice.canListen ? <Mic size={20} /> : <MicOff size={20} />}
            </button>
          </div>
          <button className="btn size-13 rounded-2xl px-0" aria-label="Send" disabled={genie.busy || !draft.trim()}>
            <SendHorizontal size={20} />
          </button>
        </div>
      </div>
    </form>
  );
}

function Start({ onSay }: { onSay: (text: string) => void }) {
  const { token, me, genie } = useTwiggy();
  const { data } = useFetch<Home>(token, "/home");
  const hour = new Date().getHours();
  const greeting = hour >= 4 && hour < 12 ? "Good morning" : hour < 17 && hour >= 12 ? "Good afternoon" : "Good evening";
  const name = me.email ? `, ${me.name.split(" ")[0]}` : "";
  const order = (dish: DishAt) => onSay(`Order ${dish.name} from ${dish.restaurant} (${dish.id})`);
  return (
    <div className="mx-auto max-w-4xl px-4 py-8 sm:px-6 sm:py-12">
      <h2 className="text-3xl leading-tight font-bold sm:text-4xl">
        {greeting}
        {name}. What do you feel like eating?
      </h2>
      <p className="text-muted mt-2 text-lg">Say it your way, in English or Hinglish. Type it or tap the microphone.</p>
      <ul className="mt-5 flex flex-wrap gap-2">
        {STARTERS.map((text) => (
          <li key={text}>
            <button className="chip" onClick={() => onSay(text)}>
              {text}
            </button>
          </li>
        ))}
      </ul>
      {data && data.usual_dishes.length > 0 && (
        <Shelf title="Your usual" dishes={data.usual_dishes} disabled={genie.busy} onPick={order} />
      )}
      {data && data.for_now.length > 0 && (
        <Shelf title={`${goodFor(data.meal)} in ${data.city}`} dishes={data.for_now} disabled={genie.busy} onPick={order} />
      )}
      {!data && <div className="loading mt-10 h-72" />}
      <p className="text-muted mt-8 max-w-xl text-sm">
        Genie may pass your messages, city, diet, allergies and budget to Google’s Gemini, which can use them to improve its
        products. Your saved address is not sent. Voice is handled by your browser.
      </p>
    </div>
  );
}

interface ShelfProps {
  title: string;
  dishes: DishAt[];
  disabled: boolean;
  onPick: (dish: DishAt) => void;
}

function Shelf({ title, dishes, disabled, onPick }: ShelfProps) {
  return (
    <section className="mt-9">
      <h3 className="mb-3 text-xl font-bold">{title}</h3>
      <div className="shelf">
        {dishes.map((dish) => (
          <DishTile key={dish.id} dish={dish} action="Order" disabled={disabled} onPick={() => onPick(dish)} />
        ))}
      </div>
    </section>
  );
}

function Bubble({ message: m, live }: { message: Message; live: boolean }) {
  const { genie, orders } = useTwiggy();
  if (m.role === "user") {
    return (
      <p className="bg-brinjal max-w-[85%] justify-self-end rounded-3xl rounded-br-md px-4 py-2.5 whitespace-pre-wrap text-white">
        {m.text}
      </p>
    );
  }
  const order = orders.orders.find((o) => o.order_id === m.orderId);
  // The rules engine lists its options as numbered lines. The cards take the place of that list.
  const [intro = "", outro = ""] = m.options ? m.text.split(/(?:^\d\. .*\n?)+/m) : [m.text];
  return (
    <div className="grid min-w-0 grid-cols-[minmax(0,1fr)] gap-3">
      {live && <Steps message={m} live />}
      {intro && <Words text={intro} failed={m.failed} />}
      {m.options && (
        <div className="shelf">
          {m.options.map((o) => (
            <DishTile
              key={o.dish_id}
              dish={o}
              action="Add"
              disabled={genie.busy}
              onPick={() => void genie.say(`Add ${o.name} from ${o.restaurant} (${o.dish_id})`)}
            />
          ))}
        </div>
      )}
      {outro && <Words text={outro} />}
      {order && (
        <div className="max-w-md">
          <OrderTracker order={order} />
        </div>
      )}
      {!live && <Steps message={m} live={false} />}
    </div>
  );
}

/** Models sometimes write **bold**. Everything else is shown exactly as text. */
function Words({ text, failed }: { text: string; failed?: boolean }) {
  return (
    <p className={`max-w-2xl text-[1.0625rem] whitespace-pre-wrap ${failed ? "text-chilli" : ""}`}>
      {text
        .trim()
        .split(/\*\*(.+?)\*\*/)
        .map((part, i) => (i % 2 ? <strong key={i}>{part}</strong> : part))}
    </p>
  );
}

/** The limits Genie picked up from the conversation, so a misreading is visible at once. */
function ActiveLimits({ limits, disabled, onClear }: { limits: Limits; disabled: boolean; onClear: () => void }) {
  const parts = [
    limits.max_total && `up to ${rupees(limits.max_total)}`,
    limits.max_eta_minutes && `within ${limits.max_eta_minutes} min`,
    limits.diet && `${label(limits.diet)} only`,
    ...(limits.avoid_allergens ?? []).map((a) => `no ${label(a)}`),
  ].filter(Boolean);
  if (!parts.length) return null;
  return (
    <div className="mb-2.5 flex flex-wrap items-center gap-1.5 text-sm">
      <span className="font-semibold">Limits for this order</span>
      {parts.map((part) => (
        <span key={part} className="bg-brinjal-soft text-brinjal rounded-full px-2.5 py-0.5 font-medium">
          {part}
        </span>
      ))}
      {(limits.max_total || limits.max_eta_minutes) && (
        <button type="button" className="link" disabled={disabled} onClick={onClear}>
          Clear
        </button>
      )}
    </div>
  );
}
