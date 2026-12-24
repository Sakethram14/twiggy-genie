import { Clock, MapPin } from "lucide-react";
import { DishArt } from "../art/DishArt";
import { rupees } from "../lib/api";
import { useTwiggy } from "../lib/app";

/** The preview Genie always shows before ordering. It reads the live cart, so it can never show an old one. */
export function ConfirmCard() {
  const { cart, genie, me } = useTwiggy();
  const { items, total, eta_minutes, restaurant_name, warnings } = cart.cart;
  if (!items.length) return null;
  return (
    <section aria-label="Confirm your order" className="border-turmeric bg-paper max-w-md overflow-hidden rounded-2xl border-2">
      <header className="bg-turmeric px-4 py-2.5">
        <h2 className="leading-tight font-bold">Waiting for your yes</h2>
        <p className="text-sm leading-snug">Nothing is ordered yet.</p>
      </header>
      <div className="p-4">
        <h3 className="font-semibold">{restaurant_name}</h3>
        <ul className="mt-2 grid gap-2">
          {items.map((item) => (
            <li key={item.dish_id} className="flex items-center gap-3">
              <DishArt name={item.name} className="size-11 shrink-0" />
              <span className="flex-1 leading-snug">
                <span className="figures font-semibold">{item.quantity} ×</span> {item.name}
              </span>
              <span className="figures font-semibold">{rupees(item.line_total)}</span>
            </li>
          ))}
        </ul>
        <div className="border-line mt-3 flex items-baseline justify-between border-t border-dashed pt-3 text-lg font-bold">
          Total <span className="figures">{rupees(total)}</span>
        </div>
        <p className="text-muted mt-1 flex items-center gap-1.5">
          <Clock size={15} aria-hidden="true" /> About {eta_minutes} min
        </p>
        <p className="text-muted flex items-start gap-1.5 leading-snug">
          <MapPin size={15} className="mt-1 shrink-0" aria-hidden="true" /> {me.profile.address}
        </p>
        {warnings.map((warning) => (
          <p key={warning} className="mt-2 text-[0.95rem] leading-snug font-medium">
            {warning}
          </p>
        ))}
        <div className="mt-4 flex flex-wrap gap-2">
          <button className="btn flex-1 whitespace-nowrap" disabled={genie.busy} onClick={() => void genie.say("Yes, place the order")}>
            Yes, place the order
          </button>
          <button className="btn-quiet" disabled={genie.busy} onClick={() => void genie.say("No")}>
            Not yet
          </button>
        </div>
      </div>
    </section>
  );
}
