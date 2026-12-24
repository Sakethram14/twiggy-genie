import { useCallback, useEffect, useRef, useState } from "react";
import { api, errorText, stream } from "./api";
import type { Cart, Limits, Message, Option, Order, ToolEvent, TurnSummary } from "./types";

/** Everything the chat stream can send. The names match `emit(...)` calls in backend/app/agent. */
interface Events {
  conversation: { conversation_id: string };
  limits: Limits;
  tool_start: { id: string; tool: string; args: Record<string, unknown> };
  tool_end: { id: string; ok: boolean; ms: number; result: Record<string, unknown> };
  text: { text: string };
  reset_text: object;
  options: { options: Option[] };
  cart: Cart;
  preview: Cart;
  order: Order;
  done: TurnSummary;
  error: { message: string };
}

/** What the server keeps of a conversation, enough to draw it again after a reload. */
interface Saved {
  conversation_id: string | null;
  limits: Limits;
  awaiting_yes: boolean;
  messages: {
    role: "user" | "assistant";
    text: string;
    cards?: { options?: { options: Option[] }; order?: Order; done?: TurnSummary };
    steps?: { id: string; tool: string; ok: boolean; ms: number }[];
  }[];
}

let nextId = 1;
const message = (role: Message["role"], text = ""): Message => ({ id: nextId++, role, text, tools: [] });

const restore = (saved: Saved): Message[] =>
  saved.messages.map((m) => ({
    ...message(m.role === "user" ? "user" : "genie", m.text),
    tools: (m.steps ?? []).map(({ id, tool, ok, ms }) => ({ id, tool, end: { ok, ms } })),
    options: m.cards?.options?.options,
    orderId: m.cards?.order?.order_id,
    summary: m.cards?.done,
  }));

export function useGenie(token: string, onCart: (cart: Cart) => void, onOrder: (order: Order) => void) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [limits, setLimits] = useState<Limits>({});
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  /** True only while the last thing Genie did was show a preview and nothing has changed since. */
  const [awaitingYes, setAwaitingYes] = useState(false);
  const conversation = useRef<string | null>(null);
  /** Set by the first action, so a slow initial load can never overwrite what the user just did. */
  const started = useRef(false);
  const answering = useRef(false);

  useEffect(() => {
    api<Saved>(token, "GET", "/conversations/latest")
      .then((saved) => {
        if (started.current) return;
        conversation.current = saved.conversation_id;
        setMessages(restore(saved));
        setLimits(saved.limits);
        setAwaitingYes(saved.awaiting_yes);
      })
      .catch(() => undefined) // the first message will show any real problem
      .finally(() => setLoading(false));
  }, [token]);

  /** Send a message. Resolves with Genie's full answer, so it can be read aloud. */
  const say = useCallback(
    async (text: string): Promise<string> => {
      if (answering.current) return "";
      answering.current = started.current = true;
      setBusy(true);
      setAwaitingYes(false);
      setMessages((all) => [...all, message("user", text), message("genie")]);
      const update = (change: (m: Message) => Partial<Message>) =>
        setMessages((all) => all.map((m, i) => (i === all.length - 1 ? { ...m, ...change(m) } : m)));

      let reply = "";
      const handle: { [Name in keyof Events]: (data: Events[Name]) => void } = {
        conversation: (d) => (conversation.current = d.conversation_id),
        limits: setLimits,
        tool_start: (d) => update((m) => ({ tools: [...m.tools, d] })),
        tool_end: (d) => {
          update((m) => ({ tools: m.tools.map((t): ToolEvent => (t.id === d.id ? { ...t, end: d } : t)) }));
          // Above ₹2,000 the first yes orders nothing: the server asks for a second one.
          if (d.result.result === "SECOND_CONFIRMATION_REQUIRED") setAwaitingYes(true);
        },
        text: (d) => {
          reply += d.text;
          update(() => ({ text: reply }));
        },
        reset_text: () => {
          reply = "";
          update(() => ({ text: reply }));
        },
        options: (d) => update(() => ({ options: d.options })),
        cart: onCart,
        preview: (d) => {
          onCart(d);
          setAwaitingYes(true);
        },
        order: (d) => {
          update(() => ({ orderId: d.order_id }));
          onOrder(d);
        },
        done: (d) => update(() => ({ summary: d })),
        error: (d) => update(() => ({ text: reply || d.message, failed: true })),
      };
      try {
        const body = { message: text, conversation_id: conversation.current };
        await stream(token, "POST", "/chat", body, (name, data) => handle[name as keyof Events]?.(data));
      } catch (error) {
        update(() => ({ text: reply || errorText(error), failed: true }));
      } finally {
        answering.current = false;
        setBusy(false);
      }
      return reply;
    },
    [token, onCart, onOrder],
  );

  const startOver = useCallback(() => {
    started.current = true;
    conversation.current = null;
    setMessages([]);
    setLimits({});
    setAwaitingYes(false);
  }, []);

  /** Call after any change made outside the chat: a yes must be to what the user has really seen. */
  const withdrawPreview = useCallback(() => setAwaitingYes(false), []);

  return { messages, limits, loading, busy, awaitingYes, say, startOver, withdrawPreview };
}
