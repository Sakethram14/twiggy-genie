import { Bike, Check, ChefHat, ClipboardCheck, House, ReceiptText, X } from "lucide-react";
import { useState } from "react";
import { errorText, rupees } from "../lib/api";
import { useTwiggy } from "../lib/app";
import type { Order, OrderStatus } from "../lib/types";

const STAGES: { status: OrderStatus; name: string; now: string; Icon: typeof Check }[] = [
  { status: "PLACED", name: "Placed", now: "Waiting for the restaurant", Icon: ReceiptText },
  { status: "ACCEPTED", name: "Accepted", now: "The restaurant has your order", Icon: ClipboardCheck },
  { status: "PREPARING", name: "Cooking", now: "Your food is being cooked", Icon: ChefHat },
  { status: "OUT_FOR_DELIVERY", name: "On the way", now: "Your food is on the way", Icon: Bike },
  { status: "DELIVERED", name: "Delivered", now: "Delivered. Enjoy your meal", Icon: House },
];
export const statusName = (status: OrderStatus) =>
  status === "CANCELLED" ? "Cancelled" : (STAGES.find((s) => s.status === status)?.name ?? status);

const clock = (at: string) => new Date(at).toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit" });

/** One order on its way, live. */
export function OrderTracker({ order }: { order: Order }) {
  const { orders } = useTwiggy();
  const [error, setError] = useState<string | null>(null);
  const [cancelling, setCancelling] = useState(false);
  const reached = new Map(order.timeline.map((e) => [e.status, e.at]));
  const cancelled = order.status === "CANCELLED";
  const position = STAGES.findIndex((s) => s.status === order.status);

  const cancel = () => {
    setCancelling(true);
    setError(null);
    orders
      .cancel(order.order_id)
      .catch((problem: unknown) => setError(errorText(problem)))
      .finally(() => setCancelling(false));
  };

  return (
    <section aria-label={`Order ${order.order_id}`} className="card p-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="text-lg leading-snug font-bold" aria-live="polite">
            {cancelled ? "Order cancelled" : STAGES[position]?.now}
          </h2>
          <p className="text-muted leading-snug">
            {order.restaurant_name}, {rupees(order.total)}
          </p>
        </div>
        {cancelled && <X className="text-chilli mt-1" aria-hidden="true" />}
      </div>
      {!cancelled && (
        <ol className="mt-4 grid grid-cols-5">
          {STAGES.map(({ status, name, Icon }, index) => {
            const at = reached.get(status);
            return (
              <li key={status} aria-current={index === position ? "step" : undefined} className="relative isolate grid content-start justify-items-center gap-1 text-center">
                {index > 0 && (
                  <span className={`absolute top-4 right-[calc(50%+1rem)] h-0.5 w-[calc(100%-2rem)] ${at ? "bg-leaf" : "bg-line"}`} aria-hidden="true" />
                )}
                <span
                  className={`relative z-10 grid size-8 place-content-center rounded-full ${
                    at ? "bg-leaf text-white" : "bg-line text-muted"
                  } ${index === position && status !== "DELIVERED" ? "ring-leaf-soft ring-4" : ""}`}
                >
                  <Icon size={16} aria-hidden="true" />
                </span>
                <span className={`text-xs leading-tight ${at ? "font-semibold" : "text-muted"}`}>{name}</span>
                {at && <time className="figures text-muted text-xs leading-none">{clock(at)}</time>}
              </li>
            );
          })}
        </ol>
      )}
      {order.can_cancel && (
        <button className="link mt-3" disabled={cancelling} onClick={cancel}>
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
