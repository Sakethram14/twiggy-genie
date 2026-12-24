import { useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError } from "./api";
import type { Cart } from "./types";

const EMPTY: Cart = { restaurant_id: null, restaurant_name: null, items: [], total: 0, eta_minutes: null, warnings: [] };
type Mode = "add" | "set" | "replace_cart";

/** The cart as the server sees it. Every change goes to the server first, which checks it and sends back the result. */
export function useCart(token: string) {
  const [cart, setCart] = useState<Cart>(EMPTY);
  /** Set by the first change, so a slow initial load can never overwrite what the user just did. */
  const touched = useRef(false);
  /** A dish from another restaurant, waiting for the user to agree to start a new cart. */
  const [conflict, setConflict] = useState<{ dishId: string; name: string } | null>(null);

  const receive = useCallback((next: Cart) => {
    touched.current = true;
    setCart(next);
  }, []);

  const reload = useCallback(async () => receive(await api<Cart>(token, "GET", "/cart")), [token, receive]);

  useEffect(() => {
    api<Cart>(token, "GET", "/cart")
      .then((saved) => touched.current || setCart(saved))
      .catch(() => undefined); // the first action will show any real problem
  }, [token]);

  const change = useCallback(
    async (dish: { id: string; name: string }, quantity: number, mode: Mode = "set") => {
      try {
        receive(await api<Cart>(token, "POST", "/cart/items", { dish_id: dish.id, quantity, mode }));
        setConflict(null);
        return true;
      } catch (error) {
        if (!(error instanceof ApiError) || error.code !== "DIFFERENT_RESTAURANT") throw error;
        setConflict({ dishId: dish.id, name: dish.name });
        return false;
      }
    },
    [token, receive],
  );

  const empty = useCallback(async () => receive(await api<Cart>(token, "DELETE", "/cart")), [token, receive]);

  return { cart, receive, reload, change, empty, conflict, dismissConflict: () => setConflict(null) };
}
