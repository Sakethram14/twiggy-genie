import { useState } from "react";
import { errorText, rupees } from "../api";
import type { Cart, Limits } from "../types";

interface Props {
  cart: Cart;
  address: string;
  limits: Limits;
  awaitingYes: boolean;
  busy: boolean;
  onQuantity: (dishId: string, quantity: number) => Promise<void>;
  onReview: () => void;
  onYes: () => void;
}

/** The cart as a kitchen order ticket. The turmeric band appears only while a yes is awaited. */
export function Ticket({ cart, address, limits, awaitingYes, busy, onQuantity, onReview, onYes }: Props) {
  const [error, setError] = useState<string | null>(null);
  const change = (dishId: string, quantity: number) => {
    setError(null);
    onQuantity(dishId, quantity).catch((problem: unknown) => setError(errorText(problem)));
  };

  if (!cart.items.length) {
    return (
      <section aria-label="Your order" className="ticket narrow px-5">
        <h2 className="text-lg font-bold">Your order</h2>
        <p className="text-muted mt-1">Dishes land here as you and Genie agree on them.</p>
      </section>
    );
  }
  const cap = limits.max_total ?? Infinity;
  return (
    <section aria-label="Your order" className="ticket narrow">
      <div className="px-5">
        <h2 className="text-lg leading-tight font-bold">{cart.restaurant_name}</h2>
        <p className="text-muted">
          About {cart.eta_minutes} min to {address}
        </p>
        <ul className="border-line mt-3 border-y border-dashed py-1">
          {cart.items.map((item) => (
            <li key={item.dish_id} className="py-2">
              <div className="flex justify-between gap-3 leading-snug">
                <span className="font-medium">{item.name}</span>
                <span className="figures">{rupees(item.line_total)}</span>
              </div>
              <div className="mt-1 flex items-center gap-1">
                <Step label={`One less ${item.name}`} disabled={busy} onClick={() => change(item.dish_id, item.quantity - 1)}>
                  −
                </Step>
                <span className="figures w-7 text-center font-semibold">{item.quantity}</span>
                <Step label={`One more ${item.name}`} disabled={busy} onClick={() => change(item.dish_id, item.quantity + 1)}>
                  +
                </Step>
                {item.quantity > 1 && <span className="figures text-muted ml-2">at {rupees(item.unit_price)}</span>}
              </div>
            </li>
          ))}
        </ul>
        <p className="mt-3 flex items-baseline justify-between text-xl font-bold">
          Total <span className="figures">{rupees(cart.total)}</span>
        </p>
        <p className="text-muted">No delivery fee or taxes on Twiggy</p>
        {cart.total > cap && <p className="text-chilli mt-2 font-medium">Over your {rupees(cap)} limit</p>}
        {cart.warnings.map((warning) => (
          <p key={warning} className="mt-2">
            {warning}
          </p>
        ))}
        {error && (
          <p role="alert" className="text-chilli mt-2">
            {error}
          </p>
        )}
      </div>
      {awaitingYes ? (
        <div className="bg-turmeric mt-4 px-5 py-3">
          <p className="font-bold">Waiting for your yes</p>
          <p className="leading-snug">Nothing is ordered yet.</p>
          <button className="btn mt-2 w-full" disabled={busy} onClick={onYes}>
            Place order for {rupees(cart.total)}
          </button>
        </div>
      ) : (
        <div className="mt-4 px-5">
          <button className="btn-quiet w-full" disabled={busy} onClick={onReview}>
            Review order
          </button>
        </div>
      )}
    </section>
  );
}

function Step({ label, ...button }: { label: string } & React.ComponentProps<"button">) {
  return (
    <button
      aria-label={label}
      className="border-line hover:border-brinjal grid size-8 place-content-center rounded-md border text-lg leading-none disabled:opacity-50"
      {...button}
    />
  );
}
