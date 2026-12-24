import { useCallback, useEffect, useState } from "react";
import { api, stream } from "./api";
import type { Order } from "./types";

const FINAL = new Set(["DELIVERED", "CANCELLED"]);
export const isActive = (order: Order) => !FINAL.has(order.status);

/** The user's orders, newest first. Orders still on their way are kept live over server-sent events. */
export function useOrders(token: string) {
  const [orders, setOrders] = useState<Order[]>([]);
  const [loading, setLoading] = useState(true);

  const upsert = useCallback((order: Order) => {
    setOrders((all) =>
      all.some((o) => o.order_id === order.order_id)
        ? all.map((o) => (o.order_id === order.order_id ? order : o))
        : [order, ...all],
    );
  }, []);

  useEffect(() => {
    api<Order[]>(token, "GET", "/orders")
      .then((saved) =>
        // Keep an order that was placed while this list was loading.
        setOrders((placed) => [...placed.filter((p) => !saved.some((s) => s.order_id === p.order_id)), ...saved]),
      )
      .catch(() => undefined)
      .finally(() => setLoading(false));
  }, [token]);

  const active = orders.filter(isActive);
  const following = active.map((o) => o.order_id).join(" ");
  useEffect(() => {
    if (!following) return;
    const stop = new AbortController();
    const follow = async (id: string) => {
      let done = false;
      while (!done && !stop.signal.aborted) {
        try {
          const onOrder = (_: string, order: Order) => {
            upsert(order);
            done = FINAL.has(order.status);
          };
          await stream(token, "GET", `/orders/${id}/stream`, undefined, onOrder, stop.signal);
        } catch {
          // Connection lost: the server keeps the timeline, so reconnecting catches up by itself.
        }
        if (!done) await new Promise((resolve) => setTimeout(resolve, 3000));
      }
    };
    for (const id of following.split(" ")) void follow(id);
    return () => stop.abort();
  }, [token, following, upsert]);

  const cancel = useCallback(
    async (orderId: string) => upsert(await api<Order>(token, "POST", `/orders/${orderId}/cancel`)),
    [token, upsert],
  );

  return { orders, active, loading, upsert, cancel };
}
