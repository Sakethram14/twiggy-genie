import { useCallback, useEffect, useState } from "react";
import { api, stream } from "./api";
import type { Order } from "./types";

const FINAL = new Set(["DELIVERED", "CANCELLED"]);

/** The user's orders, with the one being followed kept live over server-sent events. */
export function useOrders(token: string) {
  const [orders, setOrders] = useState<Order[]>([]);
  const [followedId, setFollowedId] = useState<string | null>(null);

  const upsert = useCallback((order: Order) => {
    setOrders((all) =>
      all.some((o) => o.order_id === order.order_id)
        ? all.map((o) => (o.order_id === order.order_id ? order : o))
        : [order, ...all],
    );
  }, []);

  const follow = useCallback(
    (order: Order) => {
      upsert(order);
      setFollowedId(order.order_id);
    },
    [upsert],
  );

  useEffect(() => {
    let current = true;
    api<Order[]>(token, "GET", "/orders")
      .then((all) => {
        if (!current) return;
        setOrders(all);
        const active = all.find((o) => !FINAL.has(o.status));
        if (active) setFollowedId((id) => id ?? active.order_id);
      })
      .catch(() => undefined);
    return () => {
      current = false;
    };
  }, [token]);

  useEffect(() => {
    if (!followedId) return;
    const stop = new AbortController();
    let final = false;
    const connect = async () => {
      while (!final && !stop.signal.aborted) {
        try {
          await stream(
            token,
            "GET",
            `/orders/${followedId}/stream`,
            undefined,
            (_, order: Order) => {
              upsert(order);
              final = FINAL.has(order.status);
            },
            stop.signal,
          );
        } catch {
          // Connection lost: the server keeps the timeline, so reconnecting catches up by itself.
        }
        if (!final) await new Promise((resolve) => setTimeout(resolve, 3000));
      }
    };
    void connect();
    return () => stop.abort();
  }, [token, followedId, upsert]);

  const cancel = useCallback(
    async (orderId: string) => upsert(await api<Order>(token, "POST", `/orders/${orderId}/cancel`)),
    [token, upsert],
  );

  return { orders, followed: orders.find((o) => o.order_id === followedId) ?? null, follow, cancel };
}
