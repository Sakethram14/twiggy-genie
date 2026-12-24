import { useCallback, useEffect, useRef, useState } from "react";
import { api, errorText, stream } from "./api";
import type { Cart, Limits, Message, Option, Order, Preview, ToolEvent, TurnSummary } from "./types";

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
  preview: Preview;
  order: Order;
  done: TurnSummary;
  error: { message: string };
}

const EMPTY_CART: Cart = {
  restaurant_id: null,
  restaurant_name: null,
  items: [],
  total: 0,
  eta_minutes: null,
  warnings: [],
};

let nextId = 1;
const message = (role: Message["role"], text = ""): Message => ({ id: nextId++, role, text, tools: [] });

export function useGenie(token: string, onOrder: (order: Order) => void) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [cart, setCart] = useState<Cart>(EMPTY_CART);
  const [limits, setLimits] = useState<Limits>({});
  const [busy, setBusy] = useState(false);
  /** True only while the last thing Genie did was show a preview and nothing has changed since. */
  const [awaitingYes, setAwaitingYes] = useState(false);
  const conversation = useRef<string | null>(null);
  /** Set by the first action, so a slow initial load can never overwrite what the user just did. */
  const started = useRef(false);

  useEffect(() => {
    let current = true;
    void Promise.all([
      api<Cart>(token, "GET", "/cart"),
      api<{ conversation_id: string | null; messages: { role: string; text: string }[] }>(
        token,
        "GET",
        "/conversations/latest",
      ),
    ])
      .then(([savedCart, saved]) => {
        if (!current || started.current) return;
        setCart(savedCart);
        conversation.current = saved.conversation_id;
        setMessages(saved.messages.map((m) => message(m.role === "user" ? "user" : "genie", m.text)));
      })
      .catch(() => undefined); // the first message will show any real problem
    return () => {
      current = false;
    };
  }, [token]);

  const say = useCallback(
    async (text: string) => {
      started.current = true;
      setBusy(true);
      setAwaitingYes(false);
      setMessages((all) => [...all, message("user", text), message("genie")]);
      const update = (change: (m: Message) => Partial<Message>) =>
        setMessages((all) => all.map((m, i) => (i === all.length - 1 ? { ...m, ...change(m) } : m)));

      const handle: { [Name in keyof Events]: (data: Events[Name]) => void } = {
        conversation: (d) => (conversation.current = d.conversation_id),
        limits: setLimits,
        tool_start: (d) => update((m) => ({ tools: [...m.tools, d] })),
        tool_end: (d) =>
          update((m) => ({ tools: m.tools.map((t): ToolEvent => (t.id === d.id ? { ...t, end: d } : t)) })),
        text: (d) => update((m) => ({ text: m.text + d.text })),
        reset_text: () => update(() => ({ text: "" })),
        options: (d) => update(() => ({ options: d.options })),
        cart: setCart,
        preview: (d) => {
          update(() => ({ preview: d }));
          setCart(d);
          setAwaitingYes(true);
        },
        order: (d) => {
          update(() => ({ orderId: d.order_id }));
          onOrder(d);
        },
        done: (d) => update(() => ({ summary: d })),
        error: (d) => update((m) => ({ text: m.text || d.message, failed: true })),
      };
      try {
        const body = { message: text, conversation_id: conversation.current };
        await stream(token, "POST", "/chat", body, (name, data) => handle[name as keyof Events]?.(data));
        // A second yes is still a yes to a preview: place_order answered, but nothing was ordered.
        setMessages((all) => {
          const last = all.at(-1);
          const placing = last?.tools.find((t) => t.tool === "place_order")?.end;
          if (placing?.result.result === "SECOND_CONFIRMATION_REQUIRED") setAwaitingYes(true);
          return all;
        });
      } catch (error) {
        update((m) => ({ text: m.text || errorText(error), failed: true }));
      } finally {
        setBusy(false);
      }
    },
    [token, onOrder],
  );

  /** Change a quantity on the ticket. This makes any preview stale, so a yes needs a new one. */
  const setQuantity = useCallback(
    async (dishId: string, quantity: number) => {
      started.current = true;
      const body = { dish_id: dishId, quantity, mode: "set" };
      setCart(await api<Cart>(token, "POST", "/cart/items", body));
      setAwaitingYes(false);
    },
    [token],
  );

  return { messages, cart, limits, busy, awaitingYes, say, setQuantity };
}
