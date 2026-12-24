import { createContext, use } from "react";
import type { useCart } from "./useCart";
import type { useGenie } from "./useGenie";
import type { useOrders } from "./useOrders";
import type { Me } from "./types";

/** What every signed-in page can use. Built once in SignedIn.tsx. */
export interface Twiggy {
  token: string;
  me: Me;
  cart: ReturnType<typeof useCart>;
  genie: ReturnType<typeof useGenie>;
  orders: ReturnType<typeof useOrders>;
  /** Say something to Genie from any page: opens the chat and sends it. */
  ask: (text: string) => void;
  /** Put a dish in the cart, take one out, or change how many. */
  setQuantity: (dish: { id: string; name: string }, quantity: number) => void;
  notify: (text: string, kind?: "good" | "bad") => void;
  refreshMe: () => Promise<void>;
  signIn: (token: string) => void;
  signOut: () => void;
}

export const TwiggyContext = createContext<Twiggy | null>(null);

export function useTwiggy(): Twiggy {
  const value = use(TwiggyContext);
  if (!value) throw new Error("useTwiggy() was called outside SignedIn");
  return value;
}
