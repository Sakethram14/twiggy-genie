import { Clock } from "lucide-react";
import { DishArt } from "../art/DishArt";
import { label, rupees } from "../lib/api";
import type { Option } from "../lib/types";
import { Rating, Spice, VegMark } from "../ui/Marks";

const TINTS = ["#fdeec7", "#efe4f4", "#dff0e5", "#fae2da", "#e0e9f0"];
/** The same restaurant always gets the same background. Ids look like R085. */
export const tint = (restaurantId: string) => TINTS[Number(restaurantId.slice(1)) % TINTS.length];

type Props = {
  dish: Pick<Option, "name" | "restaurant" | "restaurant_id" | "price" | "rating" | "spice_level" | "eta_minutes" | "veg_type" | "allergens">;
  action: string;
  disabled?: boolean;
  onPick: () => void;
};

/** One dish as a card, for the chat and the shelves. */
export function DishTile({ dish, action, disabled, onPick }: Props) {
  return (
    <article className="card flex w-60 shrink-0 snap-start flex-col overflow-hidden">
      <div className="relative h-32 overflow-hidden" style={{ background: tint(dish.restaurant_id) }}>
        <DishArt name={dish.name} className="absolute top-3 left-1/2 size-36 -translate-x-1/2 drop-shadow-lg" />
        <span className="absolute top-2.5 left-2.5">
          <VegMark type={dish.veg_type} />
        </span>
        <span className="absolute top-2.5 right-2.5">
          <Rating value={dish.rating} />
        </span>
      </div>
      <div className="flex flex-1 flex-col p-3.5">
        <h3 className="leading-snug font-semibold">{dish.name}</h3>
        <p className="text-muted text-[0.95rem] leading-snug">{dish.restaurant}</p>
        <p className="text-muted mt-1.5 flex flex-wrap gap-x-3 text-sm leading-snug">
          <span className="inline-flex items-center gap-1">
            <Clock size={14} aria-hidden="true" /> {dish.eta_minutes} min
          </span>
          <Spice level={dish.spice_level} />
        </p>
        {dish.allergens.length > 0 && (
          <p className="text-muted mt-1 text-sm leading-snug">Contains {dish.allergens.map(label).join(", ")}</p>
        )}
        <div className="mt-auto flex items-center justify-between gap-2 pt-3">
          <span className="figures text-lg font-bold">{rupees(dish.price)}</span>
          <button className="btn-quiet text-brinjal px-4 py-2" disabled={disabled} onClick={onPick} aria-label={`${action} ${dish.name} from ${dish.restaurant}`}>
            {action}
          </button>
        </div>
      </div>
    </article>
  );
}
