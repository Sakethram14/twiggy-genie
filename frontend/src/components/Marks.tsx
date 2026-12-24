/** India's food-label marks: a green dot for veg, a brown triangle for non-veg, and an outline for egg. */
export function VegMark({ type }: { type: "veg" | "egg" | "nonveg" }) {
  const name = { veg: "Vegetarian", egg: "Contains egg", nonveg: "Non-vegetarian" }[type];
  const color = { veg: "text-leaf", egg: "text-[#9a6b00]", nonveg: "text-chilli" }[type];
  return (
    <svg viewBox="0 0 16 16" role="img" aria-label={name} className={`size-4 shrink-0 ${color}`}>
      <rect x="1" y="1" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="1.6" />
      {type === "nonveg" ? (
        <path d="M8 4l4 7.5H4z" fill="currentColor" />
      ) : (
        <circle cx="8" cy="8" r="3.6" fill={type === "veg" ? "currentColor" : "none"} stroke="currentColor" strokeWidth="1.4" />
      )}
    </svg>
  );
}

const SPICE = ["Not spicy", "Very mild", "Mild", "Medium", "Hot", "Very hot"];
export const spiceName = (level: number) => SPICE[level] ?? "";
