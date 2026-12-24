import { useState } from "react";
import { api, label, rupees } from "../api";
import { useGenie } from "../useGenie";
import { useOrders } from "../useOrders";
import type { Me } from "../types";
import { Chat } from "./Chat";
import { ConnectAssistant } from "./ConnectAssistant";
import { OrderTracker, statusName } from "./OrderTracker";
import { Panel } from "./Panel";
import { ProfileForm } from "./ProfileForm";
import { Ticket } from "./Ticket";

interface Props {
  token: string;
  me: Me;
  onProfileSaved: () => Promise<void>;
  onSignOut: () => void;
}
type Open = "you" | "cart" | "profile" | "connect" | null;

const DIET_NAMES = { veg: "Vegetarian", jain: "Jain", eggetarian: "Eggetarian", nonveg: "Non-vegetarian" };

export function Workspace({ token, me, onProfileSaved, onSignOut }: Props) {
  const [open, setOpen] = useState<Open>(null);
  const { orders, followed, follow, cancel } = useOrders(token);
  const genie = useGenie(token, follow);
  const { profile } = me;

  const say = (text: string) => {
    setOpen(null);
    void genie.say(text);
  };

  const about = (
    <div className="grid gap-6">
      <section>
        <h2 className="mb-1 font-bold">{me.email ? me.name : "Guest"}</h2>
        <p>{DIET_NAMES[profile.diet]}</p>
        <p>{profile.allergens.length ? `No ${profile.allergens.map(label).join(", ")}` : "No allergies saved"}</p>
        <p>{profile.budget ? `Usually up to ${rupees(profile.budget)}` : "No usual budget"}</p>
        <p>{profile.address}</p>
        {me.usual_cuisines.length > 0 && <p>Often orders {me.usual_cuisines.join(" and ")}</p>}
        <button className="link mt-1" onClick={() => setOpen("profile")}>
          Edit
        </button>
      </section>
      <section>
        <h2 className="mb-1 font-bold">Orders</h2>
        {orders.length === 0 && <p className="text-muted">None yet</p>}
        <ul className="grid gap-2">
          {orders.slice(0, 5).map((o) => (
            <li key={o.order_id}>
              <button className="text-left leading-snug hover:underline" onClick={() => follow(o)}>
                {o.restaurant_name}, {rupees(o.total)}
                <span className="text-muted block">{statusName(o.status)}</span>
              </button>
            </li>
          ))}
        </ul>
      </section>
      <section className="grid justify-items-start gap-2">
        <button className="link text-left" onClick={() => setOpen("connect")}>
          Use Twiggy from another assistant
        </button>
        <button className="link" onClick={onSignOut}>
          Log out
        </button>
      </section>
    </div>
  );

  const basket = (
    <div className="grid content-start gap-4">
      <Ticket
        cart={genie.cart}
        address={profile.address}
        limits={genie.limits}
        awaitingYes={genie.awaitingYes}
        busy={genie.busy}
        onQuantity={genie.setQuantity}
        onReview={() => say("Review my order")}
        onYes={() => say("Yes, place the order")}
      />
      {followed && <OrderTracker order={followed} onCancel={cancel} />}
    </div>
  );

  return (
    <div className="flex h-dvh flex-col lg:grid lg:grid-cols-[15rem_minmax(0,1fr)_21rem] lg:grid-rows-1">
      <header className="border-line bg-paper flex items-center justify-between gap-3 border-b px-4 py-2 lg:hidden">
        <p className="text-brinjal font-bold">Twiggy Genie</p>
        <div className="flex gap-2">
          <button className="btn-quiet px-3 py-1" onClick={() => setOpen("you")}>
            You
          </button>
          <button
            className={`btn-quiet figures px-3 py-1 ${genie.awaitingYes ? "bg-turmeric border-turmeric" : ""}`}
            onClick={() => setOpen("cart")}
          >
            Cart {genie.cart.items.length > 0 && rupees(genie.cart.total)}
          </button>
        </div>
      </header>
      <aside aria-label="You" className="hidden overflow-y-auto p-5 lg:block">
        <p className="text-brinjal mb-8 text-xl font-bold">Twiggy Genie</p>
        {about}
      </aside>
      <main className="border-line bg-paper/60 flex min-h-0 flex-1 flex-col lg:border-x">
        <Chat
          messages={genie.messages}
          limits={genie.limits}
          profile={profile}
          orders={orders}
          busy={genie.busy}
          awaitingYes={genie.awaitingYes}
          onSay={say}
          onCancelOrder={cancel}
        />
      </main>
      <aside aria-label="Cart and order" className="hidden overflow-y-auto p-5 lg:block">
        {basket}
      </aside>

      {open === "you" && (
        <Panel title="You" onClose={() => setOpen(null)}>
          {about}
        </Panel>
      )}
      {open === "cart" && (
        <Panel title="Cart" onClose={() => setOpen(null)}>
          {basket}
        </Panel>
      )}
      {open === "connect" && (
        <Panel title="Connect an assistant" onClose={() => setOpen(null)}>
          <ConnectAssistant token={token} />
        </Panel>
      )}
      {open === "profile" && (
        <Panel title="Your preferences" onClose={() => setOpen(null)}>
          <ProfileForm
            initial={profile}
            submitLabel="Save"
            onSubmit={async (changed) => {
              await api(token, "PUT", "/me/profile", changed);
              await onProfileSaved();
              setOpen(null);
            }}
          />
        </Panel>
      )}
    </div>
  );
}
