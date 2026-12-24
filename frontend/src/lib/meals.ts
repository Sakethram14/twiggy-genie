const PHRASES: Record<string, string> = { snacks: "a snack", "late night": "a late bite" };

/** The server names the meal by the clock in India. "Good for snacks" would sound odd. */
export const goodFor = (meal: string) => `Good for ${PHRASES[meal] ?? meal}`;
