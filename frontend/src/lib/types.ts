/** Shapes returned by the backend. They mirror backend/app/schemas.py. */

export type Diet = "veg" | "nonveg" | "jain" | "eggetarian";

export interface Profile {
  diet: Diet;
  city: string;
  allergens: string[];
  budget: number | null;
  address: string;
  lat: number | null;
  lng: number | null;
  use_order_history: boolean;
}

export interface Me {
  name: string;
  email: string | null;
  profile: Profile;
  usual_cuisines: string[];
}

export type VegType = "veg" | "egg" | "nonveg";

export interface Dish {
  id: string;
  name: string;
  veg_type: VegType;
  spice_level: number;
  allergens: string[];
  price: number;
  rating: number;
  eta_minutes: number;
  allowed: boolean;
  blocked_reasons: string[];
}

/** A dish on its own, so it says where it comes from. */
export interface DishAt extends Dish {
  restaurant_id: string;
  restaurant: string;
}

export interface Restaurant {
  id: string;
  name: string;
  city: string;
  cuisine: string;
  rating: number;
  is_open: boolean;
  open_hours: string;
  distance_km: number;
}

export interface SearchResult {
  total_restaurants: number;
  total_dishes: number;
  restaurants: (Restaurant & { matching_dishes: Dish[] })[];
  excluded: Record<string, number>;
  did_you_mean: string[];
  dishes_here: string[];
}

export interface Menu {
  restaurant: Restaurant;
  dishes: Dish[];
}

export interface Home {
  city: string;
  meal: string;
  for_now: DishAt[];
  usual_dishes: DishAt[];
  cuisines: { name: string; restaurants: number }[];
  closed: Restaurant[];
}

export interface Line {
  dish_id: string;
  name: string;
  veg_type: VegType | null;
  quantity: number;
  unit_price: number;
  line_total: number;
}

export interface Cart {
  restaurant_id: string | null;
  restaurant_name: string | null;
  items: Line[];
  total: number;
  eta_minutes: number | null;
  warnings: string[];
}

export type OrderStatus = "PLACED" | "ACCEPTED" | "PREPARING" | "OUT_FOR_DELIVERY" | "DELIVERED" | "CANCELLED";

export interface Order {
  order_id: string;
  status: OrderStatus;
  restaurant_id: string;
  restaurant_name: string;
  items: Line[];
  total: number;
  eta_minutes: number;
  delivery_address: string;
  placed_at: string;
  timeline: { status: OrderStatus; at: string }[];
  can_cancel: boolean;
}

export interface Option {
  dish_id: string;
  name: string;
  restaurant_id: string;
  restaurant: string;
  price: number;
  rating: number;
  spice_level: number;
  eta_minutes: number;
  veg_type: VegType;
  allergens: string[];
}

export interface Limits {
  max_total?: number;
  max_eta_minutes?: number;
  diet?: string;
  avoid_allergens?: string[];
}

export interface ToolEvent {
  id: string;
  tool: string;
  /** Input and output are kept only until the page is reloaded. */
  args?: Record<string, unknown>;
  /** Missing while the call is still running. */
  end?: { ok: boolean; ms: number; result?: Record<string, unknown> };
}

export interface TurnSummary {
  engine: "llm" | "rules";
  model: string | null;
  fell_back: boolean;
  tool_calls: number;
  ms: number;
}

export interface Message {
  id: number;
  role: "user" | "genie";
  text: string;
  tools: ToolEvent[];
  options?: Option[];
  /** Set on the message that placed the order, so tracking also shows in the chat. */
  orderId?: string;
  summary?: TurnSummary;
  failed?: boolean;
}
