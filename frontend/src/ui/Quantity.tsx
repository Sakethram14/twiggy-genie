import { Minus, Plus } from "lucide-react";

interface Props {
  name: string;
  value: number;
  disabled?: boolean;
  onChange: (quantity: number) => void;
}

/** An Add button that turns into a stepper once the dish is in the cart. */
export function Quantity({ name, value, disabled, onChange }: Props) {
  if (value === 0) {
    return (
      <button className="btn-quiet text-brinjal min-w-22 px-4 py-2" disabled={disabled} onClick={() => onChange(1)} aria-label={`Add ${name}`}>
        Add
      </button>
    );
  }
  const step = "grid size-9 place-content-center disabled:opacity-45 hover:bg-brinjal-dark";
  return (
    <div className="bg-brinjal inline-flex min-w-22 items-center justify-between overflow-hidden rounded-xl text-white">
      <button className={step} disabled={disabled} onClick={() => onChange(value - 1)} aria-label={`One less ${name}`}>
        <Minus size={16} />
      </button>
      <span className="figures min-w-5 text-center font-semibold" aria-live="polite">
        {value}
      </span>
      <button className={step} disabled={disabled} onClick={() => onChange(value + 1)} aria-label={`One more ${name}`}>
        <Plus size={16} />
      </button>
    </div>
  );
}
