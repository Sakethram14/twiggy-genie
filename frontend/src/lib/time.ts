/** Every restaurant is in India, so the app shows Indian time wherever the browser is. */
const india = (options: Intl.DateTimeFormatOptions) =>
  new Intl.DateTimeFormat("en-IN", { ...options, timeZone: "Asia/Kolkata" });

const TIME = india({ hour: "numeric", minute: "2-digit" });
const DAY_AND_TIME = india({
  day: "numeric",
  month: "short",
  hour: "numeric",
  minute: "2-digit",
});
const HOUR = india({ hour: "2-digit", hourCycle: "h23" });

export const clock = (at: string) => TIME.format(new Date(at));
export const dayAndTime = (at: string) => DAY_AND_TIME.format(new Date(at));

export function greeting(now = new Date()): string {
  const hour = Number(HOUR.format(now));
  if (hour >= 4 && hour < 12) return "Good morning";
  return hour >= 12 && hour < 17 ? "Good afternoon" : "Good evening";
}

const PHRASES: Record<string, string> = {
  snacks: "a snack",
  "late night": "a late bite",
};

/** The server names the meal by the clock in India. "Good for snacks" would sound odd. */
export const goodFor = (meal: string) => `Good for ${PHRASES[meal] ?? meal}`;
