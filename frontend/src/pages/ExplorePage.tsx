import { Clock, MessageCircle, Search, X } from "lucide-react";
import { useDeferredValue, useState } from "react";
import { DishArt } from "../art/DishArt";
import { DishTile, tint } from "../components/DishTile";
import { rupees } from "../lib/api";
import { useTwiggy } from "../lib/app";
import { Link } from "../lib/router";
import { goodFor } from "../lib/meals";
import type { Home, Restaurant, SearchResult } from "../lib/types";
import { useFetch } from "../lib/useFetch";
import { Rating } from "../ui/Marks";
import { Empty, Problem } from "../ui/states";
import { Page } from "./Page";

const SORTS = { best_match: "Best match", rating: "Top rated dish", eta: "Fastest", price: "Lowest price" };
/** One dish stands for each cuisine. */
const FACE: Record<string, string> = {
  Biryani: "Veg Dum Biryani",
  Chinese: "Veg Hakka Noodles",
  Desserts: "Gulab Jamun",
  Healthy: "Quinoa Salad",
  "North Indian": "Paneer Butter Masala",
  Seafood: "Prawn Curry",
  "South Indian": "Masala Dosa",
  "Street Food": "Pani Puri",
};
const TOGGLES = [
  { key: "max_eta_minutes", value: "30", name: "Within 30 min" },
  { key: "min_rating", value: "4", name: "Rated 4 and up" },
  { key: "max_price", value: "200", name: "Under ₹200" },
  { key: "max_spice", value: "1", name: "Mild" },
  { key: "min_spice", value: "3", name: "Spicy" },
];

export function ExplorePage() {
  const { token, ask, setQuantity, genie } = useTwiggy();
  const [words, setWords] = useState("");
  const [cuisine, setCuisine] = useState<string | null>(null);
  const [sort, setSort] = useState<keyof typeof SORTS>("best_match");
  const [on, setOn] = useState<string[]>([]);
  const home = useFetch<Home>(token, "/home");

  const query = new URLSearchParams({ limit: "20", sort_by: sort });
  if (words.trim()) query.set("query", words.trim());
  if (cuisine) query.set("cuisine", cuisine);
  for (const { key, value } of TOGGLES) if (on.includes(key)) query.set(key, value);
  const found = useFetch<SearchResult>(token, `/restaurants?${useDeferredValue(query.toString())}`);

  const filtering = Boolean(words.trim() || cuisine || on.length);
  const toggle = (key: string) =>
    setOn((all) => {
      const others = key === "max_spice" ? "min_spice" : key === "min_spice" ? "max_spice" : null; // mild or spicy, not both
      return all.includes(key) ? all.filter((k) => k !== key) : [...all.filter((k) => k !== others), key];
    });
  const clear = () => {
    setWords("");
    setCuisine(null);
    setOn([]);
  };

  return (
    <Page title={home.data ? `Eat well in ${home.data.city}` : "Explore"}>
      <div className="relative">
        <Search size={20} className="text-muted absolute top-3.5 left-4" aria-hidden="true" />
        <input
          type="search"
          className="field h-13 rounded-2xl pr-28 pl-12 [&::-webkit-search-cancel-button]:hidden"
          aria-label="Search dishes and restaurants"
          placeholder="Search a dish or a restaurant"
          maxLength={120}
          value={words}
          onChange={(e) => setWords(e.target.value)}
        />
        {words.trim() && (
          <button className="btn absolute top-1.5 right-1.5 px-3 py-2.5" disabled={genie.busy} onClick={() => ask(words)}>
            <MessageCircle size={16} aria-hidden="true" /> Ask Genie
          </button>
        )}
      </div>

      {home.data && (
        <ul aria-label="Cuisines" className="shelf mt-5 gap-2">
          {home.data.cuisines.map(({ name }) => (
            <li key={name} className="shrink-0">
              <button
                aria-pressed={cuisine === name}
                onClick={() => setCuisine(cuisine === name ? null : name)}
                className="aria-pressed:bg-brinjal-soft aria-pressed:text-brinjal hover:bg-paper grid w-20 justify-items-center gap-1 rounded-2xl p-2 text-center text-sm leading-tight font-semibold transition-colors sm:w-24"
              >
                <DishArt name={FACE[name] ?? ""} className="size-14" />
                {name}
              </button>
            </li>
          ))}
        </ul>
      )}

      <div className="shelf mt-4 items-center">
        <label className="chip pr-2">
          Sort
          <select
            className="cursor-pointer bg-transparent font-semibold outline-none"
            value={sort}
            onChange={(e) => setSort(e.target.value as keyof typeof SORTS)}
          >
            {Object.entries(SORTS).map(([value, name]) => (
              <option key={value} value={value}>
                {name}
              </option>
            ))}
          </select>
        </label>
        {TOGGLES.map(({ key, name }) => (
          <button key={key} className="chip" aria-pressed={on.includes(key)} onClick={() => toggle(key)}>
            {name}
          </button>
        ))}
        {filtering && (
          <button className="link inline-flex shrink-0 items-center gap-1 px-2" onClick={clear}>
            <X size={16} aria-hidden="true" /> Clear all
          </button>
        )}
      </div>

      {!filtering && home.data && home.data.for_now.length > 0 && (
        <section className="mt-8">
          <h2 className="mb-3 text-xl font-bold">{goodFor(home.data.meal)}</h2>
          <div className="shelf">
            {home.data.for_now.map((dish) => (
              <DishTile key={dish.id} dish={dish} action="Add" onPick={() => setQuantity(dish, 1)} />
            ))}
          </div>
        </section>
      )}

      <section className="mt-8" aria-busy={found.loading}>
        {found.error ? (
          <Problem text={found.error} onRetry={found.retry} />
        ) : !found.data ? (
          <Grid>
            {Array.from({ length: 6 }, (_, i) => (
              <div key={i} className="loading h-64" />
            ))}
          </Grid>
        ) : found.data.restaurants.length === 0 ? (
          <NothingFound result={found.data} words={words} onTry={setWords} onClear={clear} />
        ) : (
          <>
            <h2 className="mb-3 text-xl font-bold">
              {found.data.total_restaurants === 1 ? "1 restaurant" : `${found.data.total_restaurants} restaurants`} for you
            </h2>
            <p className="text-muted -mt-2 mb-4">Only dishes that suit your diet and allergies are counted.</p>
            <Grid>
              {found.data.restaurants.map((place) => (
                <RestaurantCard key={place.id} place={place} showDishes={Boolean(words.trim() || on.length)} />
              ))}
            </Grid>
          </>
        )}
      </section>

      {!filtering && home.data && home.data.closed.length > 0 && (
        <section className="mt-10">
          <h2 className="mb-3 text-xl font-bold">Closed right now</h2>
          <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {home.data.closed.map((place) => (
              <li key={place.id}>
                <Link to={`/restaurants/${place.id}`} className="card text-muted hover:border-brinjal block p-4 leading-snug">
                  <span className="block font-semibold">{place.name}</span>
                  {place.cuisine}, not taking orders
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
    </Page>
  );
}

const Grid = ({ children }: { children: React.ReactNode }) => (
  <div className="grid gap-4 sm:grid-cols-2 2xl:grid-cols-3">{children}</div>
);

function RestaurantCard({ place, showDishes }: { place: SearchResult["restaurants"][number]; showDishes: boolean }) {
  const dishes = place.matching_dishes;
  const fastest = Math.min(...dishes.map((d) => d.eta_minutes));
  const cheapest = Math.min(...dishes.map((d) => d.price));
  return (
    <Link to={`/restaurants/${place.id}`} className="card group hover:shadow-lift block overflow-hidden transition-shadow">
      <Cover place={place} dishes={dishes.map((d) => d.name)} className="h-36" />
      <div className="p-4">
        <div className="flex items-start justify-between gap-2">
          <h3 className="group-hover:text-brinjal text-lg leading-tight font-bold">{place.name}</h3>
          <Rating value={place.rating} />
        </div>
        <p className="text-muted mt-1 flex flex-wrap items-center gap-x-3 leading-snug">
          <span>{place.cuisine}</span>
          <span className="inline-flex items-center gap-1">
            <Clock size={14} aria-hidden="true" /> {fastest} min
          </span>
          <span>From {rupees(cheapest)}</span>
        </p>
        {showDishes && (
          <ul className="border-line mt-3 grid gap-1 border-t pt-3 text-[0.95rem] leading-snug">
            {dishes.map((d) => (
              <li key={d.id} className="flex justify-between gap-3">
                {d.name} <span className="figures font-semibold">{rupees(d.price)}</span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </Link>
  );
}

/** A table seen from above, laid with the restaurant's own dishes. */
export function Cover({ place, dishes, wide, className }: CoverProps) {
  const kinds = [...new Set(dishes.map((name) => name.split(" (")[0] ?? name))];
  const seats = ["top-1/2 left-1/2", "top-3/4 left-[12%]", "top-1/4 left-[88%]", "top-1/4 left-[31%]", "top-3/4 left-[69%]"];
  return (
    <div className={`relative overflow-hidden ${className}`} style={{ background: tint(place.id) }} aria-hidden="true">
      {seats.slice(0, wide ? 5 : 3).map((seat, i) => (
        <DishArt
          key={seat}
          name={kinds[i % kinds.length] ?? "Veg Thali"}
          className={`absolute size-36 -translate-x-1/2 -translate-y-1/2 drop-shadow-lg ${seat} ${wide ? "sm:size-44" : ""} ${i > 2 ? "hidden sm:block" : ""}`}
        />
      ))}
    </div>
  );
}

interface CoverProps {
  place: Pick<Restaurant, "id">;
  dishes: string[];
  /** Room for five plates instead of three. */
  wide?: boolean;
  className: string;
}

const WHY: Record<string, string> = {
  ALLERGEN_CONFLICT: "contain something you avoid",
  DIET_CONFLICT: "don't suit your diet",
  OVER_PRICE: "cost more",
  TOO_SLOW: "take longer",
  TOO_SPICY: "are spicier",
  NOT_SPICY_ENOUGH: "are milder",
  LOW_RATING: "are from lower-rated places",
  RESTAURANT_CLOSED: "are from closed restaurants",
};

interface NothingProps {
  result: SearchResult;
  words: string;
  onTry: (words: string) => void;
  onClear: () => void;
}

function NothingFound({ result, words, onTry, onClear }: NothingProps) {
  const reasons = Object.entries(result.excluded).sort((a, b) => b[1] - a[1]);
  const ideas = [...result.did_you_mean, ...result.dishes_here].slice(0, 8);
  return (
    <Empty art="Pani Puri" title={words.trim() ? `Nothing for “${words.trim()}”` : "Nothing fits those filters"}>
      {reasons.length > 0 && (
        <p>
          Left out: {reasons.map(([code, count]) => `${count} that ${WHY[code] ?? "are not available"}`).join(", ")}.
        </p>
      )}
      {ideas.length > 0 && <p>You could try one of these instead.</p>}
      {ideas.length > 0 && (
        <ul className="flex flex-wrap justify-center gap-2">
          {ideas.map((name) => (
            <li key={name}>
              <button className="chip" onClick={() => onTry(name)}>
                {name}
              </button>
            </li>
          ))}
        </ul>
      )}
      <button className="btn-quiet" onClick={onClear}>
        Clear search and filters
      </button>
    </Empty>
  );
}
