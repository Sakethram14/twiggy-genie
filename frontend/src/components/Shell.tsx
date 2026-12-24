import { Compass, MapPin, MessageCircle, ReceiptText, ShoppingBag, UserRound } from "lucide-react";
import { useState, type ReactNode } from "react";
import { rupees } from "../lib/api";
import { useTwiggy } from "../lib/app";
import { Link } from "../lib/router";
import { Logo } from "../ui/Marks";
import { Sheet } from "../ui/Sheet";
import { CartTicket } from "./CartTicket";
import { OrderTracker } from "./OrderTracker";

const PLACES = [
  { to: "/", name: "Genie", Icon: MessageCircle },
  { to: "/explore", name: "Explore", Icon: Compass },
  { to: "/orders", name: "Orders", Icon: ReceiptText },
  { to: "/account", name: "Account", Icon: UserRound },
];

/** The frame around every page: navigation, the page, and the live cart. */
export function Shell({ path, children }: { path: string; children: ReactNode }) {
  const { cart, orders, genie, me } = useTwiggy();
  const [cartOpen, setCartOpen] = useState(false);
  const count = cart.cart.items.reduce((sum, item) => sum + item.quantity, 0);
  const here = (to: string) => (to === "/" ? path === "/" : path.startsWith(to) || (to === "/explore" && path.startsWith("/restaurants")));
  const current = (to: string) => (here(to) ? ("page" as const) : undefined);

  return (
    <div className="flex h-dvh flex-col lg:grid lg:grid-cols-[14.5rem_minmax(0,1fr)] xl:grid-cols-[14.5rem_minmax(0,1fr)_22.5rem]">
      <aside className="border-line bg-paper hidden flex-col border-r px-4 py-5 lg:flex">
        <Link to="/" className="mb-7 px-1">
          <Logo />
        </Link>
        <nav aria-label="Main" className="grid gap-1">
          {PLACES.map(({ to, name, Icon }) => (
            <Link
              key={to}
              to={to}
              aria-current={current(to)}
              className="text-muted hover:bg-page aria-[current]:bg-brinjal-soft aria-[current]:text-brinjal flex items-center gap-3 rounded-xl px-3 py-2.5 font-semibold transition-colors"
            >
              <Icon size={20} aria-hidden="true" />
              {name}
              {to === "/orders" && orders.active.length > 0 && <Badge>{orders.active.length}</Badge>}
            </Link>
          ))}
        </nav>
        <Link to="/account" className="border-line hover:border-brinjal mt-auto rounded-xl border p-3 leading-snug transition-colors">
          <span className="block font-semibold">{me.email ? me.name : "Guest"}</span>
          <span className="text-muted flex items-start gap-1 text-sm">
            <MapPin size={14} className="mt-0.5 shrink-0" aria-hidden="true" />
            {me.profile.address}
          </span>
        </Link>
      </aside>

      <main className="flex min-h-0 min-w-0 flex-1 flex-col">{children}</main>

      <aside aria-label="Cart and live orders" className="border-line relative hidden content-start gap-4 overflow-y-auto border-l p-5 xl:grid">
        <CartTicket />
        {orders.active.map((order) => (
          <OrderTracker key={order.order_id} order={order} />
        ))}
      </aside>

      {count > 0 && !(path === "/" && genie.awaitingYes) && (
        <button
          onClick={() => setCartOpen(true)}
          className={`mx-3 mb-2 flex items-center justify-between rounded-2xl px-4 py-3 font-semibold lg:fixed lg:right-6 lg:bottom-6 lg:z-20 lg:mx-0 lg:mb-0 lg:min-w-72 xl:hidden ${
            genie.awaitingYes ? "bg-turmeric text-ink" : "bg-brinjal text-white"
          }`}
        >
          <span className="flex items-center gap-2">
            <ShoppingBag size={19} aria-hidden="true" />
            <span className="figures">
              {count === 1 ? "1 item" : `${count} items`}, {rupees(cart.cart.total)}
            </span>
          </span>
          {genie.awaitingYes ? "Waiting for your yes" : "View cart"}
        </button>
      )}
      <nav
        aria-label="Main"
        className="border-line bg-paper grid grid-cols-4 border-t pb-[env(safe-area-inset-bottom)] lg:hidden"
      >
        {PLACES.map(({ to, name, Icon }) => (
          <Link
            key={to}
            to={to}
            aria-current={current(to)}
            className="text-muted aria-[current]:text-brinjal relative grid justify-items-center gap-0.5 py-2 text-xs font-semibold"
          >
            <Icon size={22} strokeWidth={here(to) ? 2.4 : 1.9} aria-hidden="true" />
            {name}
            {to === "/orders" && orders.active.length > 0 && (
              <span className="bg-leaf absolute top-1.5 left-1/2 ml-2 size-2.5 rounded-full ring-2 ring-white" aria-label="An order is on its way" />
            )}
          </Link>
        ))}
      </nav>
      {cartOpen && (
        <Sheet title="Your cart" onClose={() => setCartOpen(false)}>
          <CartTicket onLeave={() => setCartOpen(false)} />
        </Sheet>
      )}
    </div>
  );
}

const Badge = ({ children }: { children: ReactNode }) => (
  <span className="bg-leaf figures ml-auto grid min-w-5 place-content-center rounded-full px-1.5 text-xs leading-5 text-white">{children}</span>
);
