import { useState } from "react";
import { errorText, rupees } from "../api";
import type { Order, OrderStatus } from "../types";

const STAGES: { status: OrderStatus; name: string }[] = [
  { status: "PLACED", name: "Placed" },
  { status: "ACCEPTED", name: "Accepted" },
  { status: "PREPARING", name: "Being cooked" },
  { status: "OUT_FOR_DELIVERY", name: "On the way" },
  { status: "DELIVERED", name: "Delivered" },
];
export const statusName = (status: OrderStatus) =>
  status === "CANCELLED" ? "Cancelled" : (STAGES.find((s) => s.status === status)?.name ?? status);

const clock = (at: string) => new Date(at).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });

export function OrderTracker({ order, onCancel }: { order: Order; onCancel: (id: string) => Promise<void> }) {
  const [error, setError] = useState<string | null>(null);
  const reached = new Map(order.timeline.map((e) => [e.status, e.at]));
  const cancelled = order.status === "CANCELLED";
  const stages = cancelled
    ? [...STAGES.filter((s) => reached.has(s.status)), { status: "CANCELLED" as const, name: "Cancelled" }]
    : STAGES;
  return (
    <section aria-label={`Order ${order.order_id}`} className="border-line bg-paper rounded-xl border p-4">
      <h2 className="leading-snug font-semibold">{order.restaurant_name}</h2>
      <p className="text-muted">
        {order.order_id}, {rupees(order.total)}
      </p>
      <ol className="mt-3" aria-live="polite">
        {stages.map(({ status, name }, index) => {
          const at = reached.get(status);
          const current = status === order.status;
          const dot = !at ? "border-line" : status === "CANCELLED" ? "border-chilli bg-chilli" : "border-leaf bg-leaf";
          return (
            <li key={status} aria-current={current ? "step" : undefined} className="relative flex gap-3 pb-3 last:pb-0">
              {index < stages.length - 1 && (
                <span className={`absolute top-4 bottom-0 left-[0.4rem] w-0.5 ${at && !current ? "bg-leaf" : "bg-line"}`} />
              )}
              <span className={`mt-1.5 size-3.5 shrink-0 rounded-full border-2 ${dot}`} />
              <span className={at ? (current ? "font-semibold" : "") : "text-muted"}>{name}</span>
              {at && <time className="figures text-muted ml-auto whitespace-nowrap">{clock(at)}</time>}
            </li>
          );
        })}
      </ol>
      {order.can_cancel && (
        <button
          className="link mt-3"
          onClick={() => void onCancel(order.order_id).catch((problem: unknown) => setError(errorText(problem)))}
        >
          Cancel order
        </button>
      )}
      {error && (
        <p role="alert" className="text-chilli mt-2">
          {error}
        </p>
      )}
    </section>
  );
}
