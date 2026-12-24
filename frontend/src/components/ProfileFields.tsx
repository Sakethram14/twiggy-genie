import { LocateFixed } from "lucide-react";
import { useState, type ReactNode } from "react";
import type { Diet, Profile } from "../lib/types";
import { VegMark } from "../ui/Marks";

const CITIES = ["Bengaluru", "Chennai", "Delhi", "Hyderabad", "Mumbai", "Pune"];
export const DIETS: { value: Diet; name: string }[] = [
  { value: "veg", name: "Vegetarian" },
  { value: "jain", name: "Jain" },
  { value: "eggetarian", name: "Eggetarian" },
  { value: "nonveg", name: "Non-vegetarian" },
];
const MARKS = { veg: "veg", jain: "veg", eggetarian: "egg", nonveg: "nonveg" } as const;
const ALLERGENS: Record<string, string> = {
  peanut: "Peanut",
  tree_nut: "Tree nuts",
  dairy: "Dairy",
  gluten: "Gluten",
  soy: "Soy",
  egg: "Egg",
  shellfish: "Shellfish",
  fish: "Fish",
};

export const NEW_PROFILE: Profile = {
  diet: "veg",
  city: "Bengaluru",
  allergens: [],
  budget: null,
  address: "",
  lat: null,
  lng: null,
  use_order_history: true,
};

interface Props {
  profile: Profile;
  onChange: (change: Partial<Profile>) => void;
  /** Leave out the delivery details, for a quick start. */
  brief?: boolean;
}

export function ProfileFields({ profile, onChange, brief }: Props) {
  const [note, setNote] = useState<string | null>(null);
  const locate = () => {
    if (!navigator.geolocation) return setNote("This browser can't share a location. We use the city centre.");
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        onChange({ lat: coords.latitude, lng: coords.longitude });
        setNote("Location set. It is used for delivery times only.");
      },
      () => setNote("Your browser did not share a location. We use the city centre."),
    );
  };
  return (
    <>
      <fieldset>
        <legend className="mb-2 font-semibold">I eat</legend>
        <div className="grid grid-cols-2 gap-2">
          {DIETS.map(({ value, name }) => (
            <Choice key={value} type="radio" checked={profile.diet === value} onChange={() => onChange({ diet: value })}>
              <VegMark type={MARKS[value]} /> {name}
            </Choice>
          ))}
        </div>
      </fieldset>
      <fieldset>
        <legend className="mb-2 font-semibold">Never give me</legend>
        <div className="flex flex-wrap gap-2">
          {Object.entries(ALLERGENS).map(([value, name]) => (
            <Choice
              key={value}
              type="checkbox"
              checked={profile.allergens.includes(value)}
              onChange={(on) =>
                onChange({ allergens: on ? [...profile.allergens, value] : profile.allergens.filter((a) => a !== value) })
              }
            >
              {name}
            </Choice>
          ))}
        </div>
      </fieldset>
      <div className="grid grid-cols-2 gap-4">
        <label>
          <span className="mb-1.5 block font-semibold">City</span>
          <select
            className="field"
            value={profile.city}
            onChange={(e) => onChange({ city: e.target.value, lat: null, lng: null, address: "" })}
          >
            {CITIES.map((city) => (
              <option key={city}>{city}</option>
            ))}
          </select>
        </label>
        <label>
          <span className="mb-1.5 block font-semibold">Usual budget</span>
          <span className="relative block">
            <span className="text-muted absolute top-3 left-3.5" aria-hidden="true">
              ₹
            </span>
            <input
              className="field pl-8"
              type="number"
              inputMode="numeric"
              min={1}
              max={100000}
              placeholder="No limit"
              value={profile.budget ?? ""}
              onChange={(e) => onChange({ budget: e.target.value ? Number(e.target.value) : null })}
            />
          </span>
        </label>
      </div>
      {!brief && (
        <>
          <div>
            <label className="block">
              <span className="mb-1.5 block font-semibold">Delivery address</span>
              <input
                className="field"
                maxLength={300}
                autoComplete="street-address"
                placeholder={`${profile.city} city centre`}
                value={profile.address}
                onChange={(e) => onChange({ address: e.target.value })}
              />
            </label>
            <button type="button" className="link mt-2 inline-flex items-center gap-1.5" onClick={locate}>
              <LocateFixed size={16} aria-hidden="true" /> Use my location for delivery times
            </button>
            {note && (
              <p role="status" className="text-muted text-sm">
                {note}
              </p>
            )}
          </div>
          <label className="flex items-start gap-2.5">
            <input
              type="checkbox"
              className="accent-brinjal mt-1 size-4.5"
              checked={profile.use_order_history}
              onChange={(e) => onChange({ use_order_history: e.target.checked })}
            />
            <span>
              Learn from my orders
              <span className="text-muted block text-sm">So “my usual” works and cuisines I like come first</span>
            </span>
          </label>
        </>
      )}
    </>
  );
}

interface ChoiceProps {
  type: "radio" | "checkbox";
  checked: boolean;
  onChange: (checked: boolean) => void;
  children: ReactNode;
}

function Choice({ type, checked, onChange, children }: ChoiceProps) {
  return (
    <label className="border-line has-checked:border-brinjal has-checked:bg-brinjal-soft has-checked:text-brinjal bg-paper has-focus-visible:outline-brinjal flex items-center gap-2 rounded-xl border px-3.5 py-2.5 leading-tight font-medium has-focus-visible:outline-3">
      <input
        type={type}
        name={type === "radio" ? "diet" : undefined}
        checked={checked}
        onChange={(e) => onChange(e.target.checked)}
        className="sr-only"
      />
      {children}
    </label>
  );
}
