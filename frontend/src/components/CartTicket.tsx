import { MapPin, Trash2 } from "lucide-react";
import { DishArt } from "../art/DishArt";
import { errorText, rupees } from "../lib/api";
import { useTwiggy } from "../lib/app";
import { Link } from "../lib/router";
import { VegMark } from "../ui/Marks";
import { Quantity } from "../ui/Quantity";

/** The cart as a kitchen order ticket. The turmeric band appears only while a yes is awaited. */
export function CartTicket({ onLeave }: { onLeave?: () => void }) {
  const { cart: basket, genie, me, setQuantity, ask, notify } = useTwiggy();
  const { cart } = basket;

  if (!cart.items.length) {
    return (
      <section aria-label="Your cart" className="ticket grid justify-items-center gap-1 px-5 text-center">
        <DishArt name="Veg Thali" className="size-24 opacity-90" />
        <h2 className="mt-1 text-lg font-bold">Your cart is empty</h2>
        <p className="text-muted leading-snug">Ask Genie for something, or add dishes from a menu.</p>
      </section>
    );
  }
  const cap = genie.limits.max_total ?? Infinity;
  const act = (text: string) => {
    onLeave?.();
    ask(text);
  };
  const empty = () => {
    genie.withdrawPreview();
    basket.empty().catch((error: unknown) => notify(errorText(error), "bad"));
  };
  return (
    <section aria-label="Your cart" className="ticket">
      <div className="px-5">
        <div className="flex items-start justify-between gap-2">
          <h2 className="text-lg leading-tight font-bold">
            <Link to={`/restaurants/${cart.restaurant_id}`} onClick={onLeave} className="hover:text-brinjal">
              {cart.restaurant_name}
            </Link>
          </h2>
          <button className="icon-btn -mt-2 -mr-2.5" aria-label="Empty the cart" title="Empty the cart" disabled={genie.busy} onClick={empty}>
            <Trash2 size={18} />
          </button>
        </div>
        <p className="text-muted flex items-start gap-1.5 leading-snug">
          <MapPin size={16} className="mt-0.5 shrink-0" aria-hidden="true" />
          About {cart.eta_minutes} min to {me.profile.address}
        </p>
        <ul className="border-line divide-line mt-3 divide-y divide-dashed border-y border-dashed">
          {cart.items.map((item) => (
            <li key={item.dish_id} className="grid grid-cols-[1fr_auto] items-center gap-x-3 gap-y-1 py-3">
              <span className="flex items-start gap-2 leading-snug font-medium">
                {item.veg_type && (
                  <span className="mt-0.5">
                    <VegMark type={item.veg_type} />
                  </span>
                )}
                {item.name}
              </span>
              <span className="figures text-right font-semibold">{rupees(item.line_total)}</span>
              <span className="figures text-muted text-sm">{rupees(item.unit_price)} each</span>
              <Quantity
                name={item.name}
                value={item.quantity}
                disabled={genie.busy}
                onChange={(quantity) => setQuantity({ id: item.dish_id, name: item.name }, quantity)}
              />
            </li>
          ))}
        </ul>
        <p className="mt-3 flex items-baseline justify-between text-xl font-bold">
          Total <span className="figures">{rupees(cart.total)}</span>
        </p>
        <p className="text-muted text-sm">No delivery fee or taxes on Twiggy</p>
        {cart.total > cap && <p className="text-chilli mt-2 font-medium">Over your {rupees(cap)} limit for this order</p>}
        {cart.warnings.map((warning) => (
          <p key={warning} className="mt-2 text-[0.95rem] leading-snug">
            {warning}
          </p>
        ))}
      </div>
      {genie.awaitingYes ? (
        <div className="bg-turmeric mt-4 px-5 py-4">
          <p className="text-lg leading-tight font-bold">Waiting for your yes</p>
          <p className="leading-snug">Nothing is ordered yet.</p>
          <button className="btn mt-3 w-full" disabled={genie.busy} onClick={() => act("Yes, place the order")}>
            Place order for {rupees(cart.total)}
          </button>
        </div>
      ) : (
        <div className="mt-4 px-5">
          <button className="btn w-full" disabled={genie.busy} onClick={() => act("Review my order")}>
            Review order
          </button>
        </div>
      )}
    </section>
  );
}
