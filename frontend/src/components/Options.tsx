import { label, rupees } from "../api";
import type { Limits, Option, Profile } from "../types";
import { spiceName, VegMark } from "./Marks";

interface Props {
  options: Option[];
  limits: Limits;
  profile: Profile;
  disabled: boolean;
  onAdd: (option: Option) => void;
}

export function Options({ options, limits, profile, disabled, onAdd }: Props) {
  const avoided = [...new Set([...profile.allergens, ...(limits.avoid_allergens ?? [])])];
  return (
    <ul className="divide-line border-line bg-paper mt-3 divide-y rounded-xl border">
      {options.map((o) => (
        <li key={o.dish_id} className="flex items-center gap-3 p-3 sm:px-4">
          <div className="min-w-0 flex-1">
            <p className="flex items-center gap-2 leading-snug font-semibold">
              <VegMark type={o.veg_type} />
              {o.name}
            </p>
            <p className="text-muted leading-snug">
              {o.restaurant}, rated {o.rating}
            </p>
            <p className="text-muted leading-snug">
              {spiceName(o.spice_level)}, about {o.eta_minutes} min
              {o.allergens.length > 0 && `, contains ${o.allergens.map(label).join(", ")}`}
              {avoided.length > 0 && `, no declared ${avoided.map(label).join(" or ")}`}
            </p>
          </div>
          <div className="grid justify-items-end gap-1.5">
            <span className="figures font-semibold">{rupees(o.price)}</span>
            <button
              className="btn-quiet px-3 py-1"
              disabled={disabled}
              onClick={() => onAdd(o)}
              aria-label={`Add ${o.name} from ${o.restaurant}`}
            >
              Add
            </button>
          </div>
        </li>
      ))}
    </ul>
  );
}
