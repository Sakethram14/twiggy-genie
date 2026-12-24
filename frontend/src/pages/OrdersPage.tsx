import { DishArt } from "../art/DishArt";
import { OrderTracker, statusName } from "../components/OrderTracker";
import { ApiError, errorText, rupees } from "../lib/api";
import { useTwiggy } from "../lib/app";
import { Link, navigate } from "../lib/router";
import type { Order } from "../lib/types";
import { isActive } from "../lib/useOrders";
import { Empty } from "../ui/states";
import { Page } from "./Page";

const when = (at: string) =>
  new Date(at).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });

export function OrdersPage() {
  const { orders, cart, genie, ask, notify } = useTwiggy();
  const past = orders.orders.filter((o) => !isActive(o));

  /** Put the same dishes back in the cart. The server checks each one again, so a dish can be refused today. */
  const again = async (order: Order) => {
    genie.withdrawPreview();
    const refused: string[] = [];
    let mode: "add" | "replace_cart" = "replace_cart";
    for (const item of order.items) {
      try {
        await cart.change({ id: item.dish_id, name: item.name }, item.quantity, mode);
        mode = "add";
      } catch (error) {
        if (!(error instanceof ApiError)) throw error;
        refused.push(errorText(error));
      }
    }
    if (refused.length) notify(refused.join(" "), "bad");
    if (refused.length < order.items.length) ask("Review my order");
  };

  return (
    <Page title="Orders">
      {orders.active.length > 0 && (
        <section className="mb-8 grid gap-4 xl:hidden">
          {orders.active.map((order) => (
            <OrderTracker key={order.order_id} order={order} />
          ))}
        </section>
      )}
      {orders.loading && !orders.orders.length && <div className="loading h-40" />}
      {!orders.loading && orders.orders.length === 0 && (
        <Empty art="Masala Dosa" title="No orders yet">
          <p>Tell Genie what you feel like eating. Your orders and their live status show up here.</p>
          <button className="btn" onClick={() => navigate("/")}>
            Ask Genie
          </button>
        </Empty>
      )}
      <ul className="grid gap-4">
        {(orders.active.length ? [...orders.active, ...past] : past).map((order) => (
          <li key={order.order_id} className={`card p-4 sm:p-5 ${isActive(order) ? "max-xl:hidden" : ""}`}>
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h2 className="text-lg leading-tight font-bold">
                  <Link to={`/restaurants/${order.restaurant_id}`} className="hover:text-brinjal">
                    {order.restaurant_name}
                  </Link>
                </h2>
                <p className="text-muted text-[0.95rem]">
                  {when(order.placed_at)}, {order.order_id}
                </p>
              </div>
              <span
                className={`rounded-full px-3 py-1 text-sm font-semibold ${
                  order.status === "CANCELLED" ? "bg-chilli-soft text-chilli" : "bg-leaf-soft text-leaf"
                }`}
              >
                {statusName(order.status)}
              </span>
            </div>
            <ul className="mt-3 grid gap-2">
              {order.items.map((item) => (
                <li key={item.dish_id} className="flex items-center gap-3 leading-snug">
                  <DishArt name={item.name} className="size-10 shrink-0" />
                  <span className="flex-1">
                    <span className="figures font-semibold">{item.quantity} ×</span> {item.name}
                  </span>
                  <span className="figures">{rupees(item.line_total)}</span>
                </li>
              ))}
            </ul>
            <div className="border-line mt-4 flex items-center justify-between border-t pt-3">
              <span className="figures text-lg font-bold">{rupees(order.total)}</span>
              <button className="btn-quiet" disabled={genie.busy} onClick={() => void again(order)}>
                Order again
              </button>
            </div>
          </li>
        ))}
      </ul>
    </Page>
  );
}
