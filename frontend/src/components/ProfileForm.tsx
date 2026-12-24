import { useState, type FormEvent, type ReactNode } from "react";
import { errorText } from "../api";
import type { Diet, Profile } from "../types";

const CITIES = ["Bengaluru", "Chennai", "Delhi", "Hyderabad", "Mumbai", "Pune"];
const DIETS: { value: Diet; name: string }[] = [
  { value: "veg", name: "Vegetarian" },
  { value: "jain", name: "Jain" },
  { value: "eggetarian", name: "Eggetarian" },
  { value: "nonveg", name: "Non-vegetarian" },
];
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
  initial: Profile;
  submitLabel: string;
  /** Leave out the delivery details, for a quick start. */
  brief?: boolean;
  before?: ReactNode;
  onSubmit: (profile: Profile, form: FormData) => Promise<void>;
}

export function ProfileForm({ initial, submitLabel, brief, before, onSubmit }: Props) {
  const [profile, setProfile] = useState(initial);
  const [located, setLocated] = useState(false);
  const [status, setStatus] = useState<{ busy: boolean; error?: string }>({ busy: false });
  const set = (change: Partial<Profile>) => setProfile((p) => ({ ...p, ...change }));

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setStatus({ busy: true });
    try {
      await onSubmit(profile, form);
      setStatus({ busy: false });
    } catch (error) {
      setStatus({ busy: false, error: errorText(error) });
    }
  };

  const useLocation = () =>
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        set({ lat: coords.latitude, lng: coords.longitude });
        setLocated(true);
      },
      () => setStatus({ busy: false, error: "Your browser did not share a location. We will use the city centre." }),
    );

  return (
    <form onSubmit={submit} className="grid gap-5">
      {before}
      <fieldset>
        <legend className="mb-2 font-semibold">I eat</legend>
        <div className="grid grid-cols-2 gap-2">
          {DIETS.map(({ value, name }) => (
            <Choice key={value} type="radio" checked={profile.diet === value} onChange={() => set({ diet: value })}>
              {name}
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
                set({ allergens: on ? [...profile.allergens, value] : profile.allergens.filter((a) => a !== value) })
              }
            >
              {name}
            </Choice>
          ))}
        </div>
      </fieldset>
      <div className="grid grid-cols-2 gap-4">
        <label>
          <span className="mb-1 block font-semibold">City</span>
          <select
            className="field"
            value={profile.city}
            onChange={(e) => set({ city: e.target.value, lat: null, lng: null, address: "" })}
          >
            {CITIES.map((city) => (
              <option key={city}>{city}</option>
            ))}
          </select>
        </label>
        <label>
          <span className="mb-1 block font-semibold">Usual budget in ₹</span>
          <input
            className="field"
            type="number"
            min={1}
            max={100000}
            placeholder="No limit"
            value={profile.budget ?? ""}
            onChange={(e) => set({ budget: e.target.value ? Number(e.target.value) : null })}
          />
        </label>
      </div>
      {!brief && (
        <>
          <label>
            <span className="mb-1 block font-semibold">Delivery address</span>
            <input
              className="field"
              maxLength={300}
              placeholder={`${profile.city} city centre`}
              value={profile.address}
              onChange={(e) => set({ address: e.target.value })}
            />
          </label>
          <div className="-mt-3 flex flex-wrap items-baseline justify-between gap-2">
            <button type="button" className="link" onClick={useLocation}>
              Use my location for delivery times
            </button>
            {located && <span className="text-muted">Location set</span>}
          </div>
          <label className="flex items-start gap-2">
            <input
              type="checkbox"
              className="accent-brinjal mt-1.5 size-4"
              checked={profile.use_order_history}
              onChange={(e) => set({ use_order_history: e.target.checked })}
            />
            <span>Rank cuisines I order often a little higher</span>
          </label>
        </>
      )}
      {status.error && (
        <p role="alert" className="text-chilli font-medium">
          {status.error}
        </p>
      )}
      <button className="btn py-2.5" disabled={status.busy}>
        {submitLabel}
      </button>
    </form>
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
    <label className="border-line has-checked:border-brinjal has-checked:bg-brinjal-soft bg-paper flex items-center gap-2 rounded-lg border px-3 py-1.5">
      <input
        type={type}
        name={type === "radio" ? "diet" : undefined}
        checked={checked}
        onChange={(e) => onChange(e.target.checked)}
        className="accent-brinjal size-4 shrink-0"
      />
      {children}
    </label>
  );
}
