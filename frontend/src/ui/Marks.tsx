import { Flame, Star } from "lucide-react";
import type { VegType } from "../lib/types";

/** India's food-label marks: a green dot for veg, a brown triangle for non-veg, and an outline for egg. */
export function VegMark({ type }: { type: VegType }) {
  const name = { veg: "Vegetarian", egg: "Contains egg", nonveg: "Non-vegetarian" }[type];
  const color = { veg: "text-leaf", egg: "text-[#946500]", nonveg: "text-chilli" }[type];
  return (
    <svg viewBox="0 0 16 16" role="img" aria-label={name} className={`size-4 shrink-0 ${color}`}>
      <rect x="1" y="1" width="14" height="14" rx="2" fill="#fff" stroke="currentColor" strokeWidth="1.6" />
      {type === "nonveg" ? (
        <path d="M8 4l4 7.5H4z" fill="currentColor" />
      ) : (
        <circle cx="8" cy="8" r="3.6" fill={type === "veg" ? "currentColor" : "none"} stroke="currentColor" strokeWidth="1.4" />
      )}
    </svg>
  );
}

const SPICE = ["Not spicy", "Very mild", "Mild", "Medium spicy", "Hot", "Very hot"];

export function Spice({ level }: { level: number }) {
  return (
    <span className={`inline-flex items-center gap-1 ${level >= 3 ? "text-chilli" : ""}`}>
      {level >= 3 && <Flame size={14} aria-hidden="true" />}
      {SPICE[level]}
    </span>
  );
}

export function Rating({ value }: { value: number }) {
  return (
    <span className="bg-leaf figures inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-sm leading-tight font-semibold text-white">
      <span className="sr-only">Rated</span>
      {value.toFixed(1)}
      <Star size={11} fill="currentColor" aria-hidden="true" />
    </span>
  );
}

export function Logo({ light = false }: { light?: boolean }) {
  return (
    <span className="inline-flex items-center gap-2.5 text-xl font-bold tracking-tight [font-stretch:92%]">
      <img src="/icon.svg" alt="" className={`size-9 rounded-[0.6rem] ${light ? "ring-1 ring-white/25" : ""}`} />
      Twiggy Genie
    </span>
  );
}
