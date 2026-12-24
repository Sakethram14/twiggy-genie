import { ArrowLeft, Clock, MapPin } from "lucide-react";
import { useState } from "react";
import { DishArt } from "../art/DishArt";
import { tint } from "../components/DishTile";
import { label, rupees } from "../lib/api";
import { useTwiggy } from "../lib/app";
import { Link } from "../lib/router";
import type { Dish, Menu } from "../lib/types";
import { useFetch } from "../lib/useFetch";
import { Rating, Spice, VegMark } from "../ui/Marks";
import { Quantity } from "../ui/Quantity";
import { Problem } from "../ui/states";
import { Cover } from "./ExplorePage";
import { Page } from "./Page";

export function RestaurantPage({ id }: { id: string }) {
  const { token, cart, setQuantity, me } = useTwiggy();
  const { data, error, retry } = useFetch<Menu>(token, `/restaurants/${id}/menu`);
  const [words, setWords] = useState("");

  const back = (
    <Link to="/explore" className="link mb-4 inline-flex items-center gap-1.5">
      <ArrowLeft size={18} aria-hidden="true" /> All restaurants
    </Link>
  );
  if (error)
    return (
      <Page>
        {back}
        <Problem text={error} onRetry={retry} />
      </Page>
    );
  if (!data)
    return (
      <Page>
        {back}
        <div className="loading h-44" />
        <div className="loading mt-6 h-96" />
      </Page>
    );

  const { restaurant } = data;
  const matches = data.dishes.filter((d) => d.name.toLowerCase().includes(words.trim().toLowerCase()));
  const yours = matches.filter((d) => d.allowed).sort((a, b) => b.rating - a.rating);
  const notYours = matches.filter((d) => !d.allowed);
  const inCart = new Map(cart.cart.items.map((i) => [i.dish_id, i.quantity]));

  return (
    <Page>
      {back}
      <header className="card overflow-hidden">
        <Cover place={restaurant} dishes={data.dishes.map((d) => d.name)} wide className="h-40 sm:h-52" />
        <div className="p-5">
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-3xl leading-tight font-bold">{restaurant.name}</h1>
            <Rating value={restaurant.rating} />
          </div>
          <p className="text-muted mt-1 flex flex-wrap gap-x-4 gap-y-1">
            <span>{restaurant.cuisine}</span>
            <span className="inline-flex items-center gap-1.5">
              <MapPin size={16} aria-hidden="true" /> {restaurant.distance_km} km away
            </span>
            <span className="inline-flex items-center gap-1.5">
              <Clock size={16} aria-hidden="true" /> {restaurant.open_hours.replace("-", " to ")}
            </span>
          </p>
          {!restaurant.is_open && (
            <p className="bg-chilli-soft text-chilli mt-3 rounded-xl px-3.5 py-2.5 font-semibold">
              Closed right now. You can read the menu but not order.
            </p>
          )}
          {restaurant.city !== me.profile.city && (
            <p className="bg-turmeric-soft mt-3 rounded-xl px-3.5 py-2.5">
              This restaurant is in {restaurant.city}. Your address is in {me.profile.city}.
            </p>
          )}
        </div>
      </header>

      <div className="mt-7 mb-3 flex flex-wrap items-end justify-between gap-3">
        <h2 className="text-xl font-bold">{yours.length === 1 ? "1 dish" : `${yours.length} dishes`} for you</h2>
        <input
          type="search"
          className="field h-11 sm:max-w-64"
          aria-label="Search this menu"
          placeholder="Search this menu"
          value={words}
          onChange={(e) => setWords(e.target.value)}
        />
      </div>
      {yours.length === 0 && <p className="text-muted">Nothing here suits you. Try another restaurant or ask Genie.</p>}
      <ul className="grid gap-3 md:grid-cols-2">
        {yours.map((dish) => (
          <li key={dish.id} className="card flex items-center gap-4 p-3 pr-4">
            <Picture dish={dish} restaurantId={restaurant.id} />
            <div className="min-w-0 flex-1">
              <h3 className="flex items-start gap-2 leading-snug font-semibold">
                <span className="mt-0.5">
                  <VegMark type={dish.veg_type} />
                </span>
                {dish.name}
              </h3>
              <Facts dish={dish} />
              <div className="mt-1.5 flex items-center justify-between gap-3">
                <span className="figures text-lg font-bold">{rupees(dish.price)}</span>
                <Quantity
                  name={dish.name}
                  value={inCart.get(dish.id) ?? 0}
                  disabled={!restaurant.is_open}
                  onChange={(quantity) => setQuantity(dish, quantity)}
                />
              </div>
            </div>
          </li>
        ))}
      </ul>

      {notYours.length > 0 && (
        <details className="mt-8">
          <summary className="text-xl font-bold">{notYours.length} not for you</summary>
          <p className="text-muted mt-1 mb-3">Genie and the cart refuse these because of your profile.</p>
          <ul className="grid gap-3 md:grid-cols-2">
            {notYours.map((dish) => (
              <li key={dish.id} className="card flex items-center gap-4 p-3 pr-4 opacity-75">
                <Picture dish={dish} restaurantId={restaurant.id} />
                <div className="min-w-0">
                  <h3 className="flex items-start gap-2 leading-snug font-semibold">
                    <span className="mt-0.5">
                      <VegMark type={dish.veg_type} />
                    </span>
                    {dish.name}
                  </h3>
                  {dish.blocked_reasons.map((reason) => (
                    <p key={reason} className="text-chilli text-[0.95rem] leading-snug">
                      {reason}
                    </p>
                  ))}
                </div>
              </li>
            ))}
          </ul>
        </details>
      )}
    </Page>
  );
}

const Picture = ({ dish, restaurantId }: { dish: Dish; restaurantId: string }) => (
  <div className="grid size-24 shrink-0 place-content-center rounded-xl" style={{ background: tint(restaurantId) }}>
    <DishArt name={dish.name} className="size-21 drop-shadow-md" />
  </div>
);

const Facts = ({ dish }: { dish: Dish }) => (
  <p className="text-muted flex flex-wrap gap-x-3 text-[0.95rem] leading-snug">
    <span>Rated {dish.rating}</span>
    <span>{dish.eta_minutes} min</span>
    <Spice level={dish.spice_level} />
    {dish.allergens.length > 0 && <span>Contains {dish.allergens.map(label).join(", ")}</span>}
  </p>
);
