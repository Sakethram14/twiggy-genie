import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Shell } from "./components/Shell";
import { errorText } from "./lib/api";
import { TwiggyContext, type Twiggy } from "./lib/app";
import { navigate, usePath } from "./lib/router";
import type { Me } from "./lib/types";
import { useCart } from "./lib/useCart";
import { useGenie } from "./lib/useGenie";
import { useOrders } from "./lib/useOrders";
import { AccountPage } from "./pages/AccountPage";
import { ExplorePage } from "./pages/ExplorePage";
import { GeniePage } from "./pages/GeniePage";
import { OrdersPage } from "./pages/OrdersPage";
import { RestaurantPage } from "./pages/RestaurantPage";
import { Sheet } from "./ui/Sheet";

interface Props {
  token: string;
  me: Me;
  firstWords: string;
  refreshMe: () => Promise<void>;
  signIn: (token: string) => void;
  signOut: () => void;
}

/** Everything behind the start page. Holds the state that pages share, and picks the page from the address. */
export function SignedIn({ token, me, firstWords, refreshMe, signIn, signOut }: Props) {
  const path = usePath();
  const cart = useCart(token);
  const orders = useOrders(token);
  const genie = useGenie(token, cart.receive, orders.upsert);
  const [toast, setToast] = useState<{ text: string; kind: "good" | "bad" } | null>(null);
  const { say, withdrawPreview } = genie;
  const { change } = cart;

  const notify = useCallback((text: string, kind: "good" | "bad" = "good") => setToast({ text, kind }), []);
  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => setToast(null), toast.kind === "bad" ? 6000 : 2500);
    return () => clearTimeout(timer);
  }, [toast]);

  const ask = useCallback(
    (text: string) => {
      navigate("/");
      void say(text);
    },
    [say],
  );

  const setQuantity = useCallback<Twiggy["setQuantity"]>(
    (dish, quantity) => {
      withdrawPreview(); // the old preview no longer matches the cart
      change(dish, quantity)
        .then((changed) => changed && quantity === 1 && notify(`${dish.name} is in your cart`))
        .catch((error: unknown) => notify(errorText(error), "bad"));
    },
    [change, withdrawPreview, notify],
  );

  const asked = useRef(false);
  useEffect(() => {
    if (!firstWords || asked.current) return;
    asked.current = true;
    ask(firstWords);
  }, [firstWords, ask]);

  const value = useMemo<Twiggy>(
    () => ({ token, me, cart, genie, orders, ask, setQuantity, notify, refreshMe, signIn, signOut }),
    [token, me, cart, genie, orders, ask, setQuantity, notify, refreshMe, signIn, signOut],
  );

  const restaurant = /^\/restaurants\/(\w+)$/.exec(path)?.[1];
  const page = restaurant ? (
    <RestaurantPage key={restaurant} id={restaurant} />
  ) : path === "/explore" ? (
    <ExplorePage />
  ) : path === "/orders" ? (
    <OrdersPage />
  ) : path === "/account" ? (
    <AccountPage />
  ) : (
    <GeniePage />
  );

  return (
    <TwiggyContext value={value}>
      <Shell path={path}>{page}</Shell>
      {cart.conflict && (
        <Sheet title="Start a new cart?" onClose={cart.dismissConflict}>
          <p>
            Your cart has dishes from {cart.cart.restaurant_name}, and one order goes to one restaurant. Adding{" "}
            {cart.conflict.name} empties it first.
          </p>
          <div className="mt-5 flex flex-wrap gap-2">
            <button
              className="btn flex-1"
              onClick={() => {
                if (!cart.conflict) return;
                const { dishId, name } = cart.conflict;
                change({ id: dishId, name }, 1, "replace_cart")
                  .then(() => notify(`New cart with ${name}`))
                  .catch((error: unknown) => notify(errorText(error), "bad"));
              }}
            >
              Start a new cart
            </button>
            <button className="btn-quiet" onClick={cart.dismissConflict}>
              Keep my cart
            </button>
          </div>
        </Sheet>
      )}
      <div aria-live="polite" className="pointer-events-none fixed inset-x-0 top-4 z-50 grid justify-items-center px-4">
        {toast && (
          <p className={`shadow-lift rounded-xl px-4 py-2.5 font-medium text-white ${toast.kind === "bad" ? "bg-chilli" : "bg-ink"}`}>
            {toast.text}
          </p>
        )}
      </div>
    </TwiggyContext>
  );
}
