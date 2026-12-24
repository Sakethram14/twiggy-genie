"""The rules engine: Genie without a language model.

It answers when no provider is configured or the provider fails, and serves as the baseline in the
evals. It covers the common requests in English and simple Hinglish, and asks when it is unsure.
"""

import math
from collections.abc import Callable
from typing import Any

from app.agent.state import AgentState, Offer, Option
from app.agent.tools import Toolbox, ToolResult, option_from_usual, options_from
from app.agent.understand import Understanding
from app.guardrails import NAME_IMPLIES
from app.meals import SUITS, india_now, meal_at
from app.money import rupees
from app.schemas import ProfileOut

MEATS = {"prawn", "crab", "fish", "mutton"}
CLARIFY = (
    "Happy to help. What are you in the mood for? A dish or cuisine is enough to start, "
    "and you can add a budget or a time limit."
)


def describe(option: Option) -> str:
    return f"{option.name} from {option.restaurant}, {rupees(option.price)}, about {option.eta_minutes} min"


def listing(options: list[Option]) -> str:
    return "\n".join(f"{i}. {describe(o)}" for i, o in enumerate(options, 1))


class RulesEngine:
    def __init__(self, box: Toolbox, profile: ProfileOut, had_preview: bool):
        self.box = box
        self.had_preview = had_preview  # a preview was on the table until this message
        self.state: AgentState = box.state
        self.said: Understanding = box.said
        self.avoid = sorted({*profile.allergens, *box.state.avoid_allergens})

    async def reply(self) -> str:
        handler = getattr(self, f"_on_{self.said.intent}")
        return await handler()

    # --- finding food -----------------------------------------------------------------------

    async def _on_search(self) -> str:
        said, state = self.said, self.state
        refining = not said.query and not said.cuisine and bool(state.query or state.cuisine or state.shown)
        if refining and self._only_new_caps() and (cart := await self._cart_with_new_caps()):
            return cart
        if not refining:
            state.query, state.cuisine = said.query, said.cuisine
            state.quantity = said.quantity or 1
            state.ordering = said.wants_order
        elif said.quantity:
            state.quantity = said.quantity
        extra = self._relative_limits() if refining else {}
        found = await self._search(state.query, state.cuisine, **extra)
        if not found:
            return await self._nothing_found(extra)
        if state.ordering:
            return await self.choose(found[0], others=found[1:3])
        state.shown = found[:3]
        return f"Here is what fits:\n{listing(state.shown)}\nTell me which one, or say what to change."

    def _only_new_caps(self) -> bool:
        """The message changes the budget or the time, and nothing about the food."""
        said = self.said
        food = (said.quantity, said.relative, said.diet, said.avoid_allergens, said.min_spice, said.max_spice)
        return bool(said.max_total or said.max_eta_minutes or said.clears_limits) and not any(food)

    async def _cart_with_new_caps(self) -> str | None:
        """ "Okay, up to 700" after a cart was too expensive: check that cart again before looking for other food."""
        cart = (await self.box.call("view_cart")).data
        on_the_table = {o.dish_id for o in self.state.shown}
        if not any(item["dish_id"] in on_the_table for item in cart["items"]):
            return None
        checked = await self.preview("That works.")
        return checked if self.state.pending else None

    async def _search(self, query: str, cuisine: str | None, **extra: float | None) -> list[Option]:
        state = self.state
        # The budget covers the whole order, so each portion gets its share, rounded down to the paisa.
        cap = math.floor(state.max_total / state.quantity * 100) / 100 if state.max_total else None
        args = {"min_spice": state.min_spice, "max_spice": state.max_spice, "max_price": cap, **extra}
        self.last_result = await self.box.call("search_restaurants", query=query or None, cuisine=cuisine, **args)
        best_per_restaurant: dict[str, Option] = {}
        for option in self.box.found if self.last_result.ok else []:
            best_per_restaurant.setdefault(option.restaurant_id, option)
        if len(best_per_restaurant) == 1:  # one restaurant, perhaps asked for by name: show more of its menu
            return self.box.found
        return list(best_per_restaurant.values())

    def _relative_limits(self) -> dict[str, float | None]:
        """'cheaper', 'faster' and 'less spicy' are relative to the best dish shown last."""
        if not self.said.relative or not self.state.shown:
            return {}
        last = self.state.shown[0]
        changes: dict[str, dict[str, float | None]] = {
            "cheaper": {"max_price": max(1, last.price - 1)},
            "faster": {"max_eta_minutes": max(1, last.eta_minutes - 1)},
            "milder": {"min_spice": None, "max_spice": max(0, last.spice_level - 1)},
            "spicier": {"max_spice": None, "min_spice": min(5, last.spice_level + 1)},
        }
        return changes[self.said.relative]

    async def _nothing_found(self, extra: dict[str, float | None]) -> str:
        """Say why, never relax a safety rule, and offer the closest thing that keeps every limit."""
        state, wanted = self.state, self.state.query or self.state.cuisine or "that"
        if not self.last_result.ok:
            return self.last_result.message
        if extra:
            return (
                f"Nothing {self.said.relative} than {state.shown[0].name} fits your other limits. Want to change one?"
            )
        data = self.last_result.data
        if data["did_you_mean"] and any(word.isdigit() for word in state.query.split()):
            name = data["did_you_mean"][0]
            state.query = name.lower()
            state.shown = (await self._search(state.query, None))[:1]
            here = self.box.found[:3]
            if here:
                state.shown = here
                return (
                    f"I can't find a restaurant called {wanted.title()} in {data['city']}. The closest name is {name}. "
                    f"Its top-rated dishes that suit you:\n{listing(here)}\nWant one of these?"
                )
        reason = self._why_nothing(wanted, data)
        alternatives = await self._alternatives()
        state.ordering = False
        if not alternatives:
            return f"{reason} Nothing else fits your limits either. Would you like to change the budget, time or spice?"
        state.shown = alternatives[:3]
        text = f"{reason} The closest I can offer:\n{listing(state.shown)}"
        if state.quantity == 1:
            return f"{text}\nWant one of these?"
        top = state.shown[0]
        state.offer = Offer(dish_id=top.dish_id, quantity=state.quantity)
        total = top.price * state.quantity
        twice = " That is above ₹2,000, so I will ask you to confirm twice." if total > 2000 else ""
        return f"{text}\nShall I add {state.quantity} × {top.name} for {rupees(total)}?{twice}"

    def _why_nothing(self, wanted: str, data: dict[str, Any]) -> str:
        excluded = data["excluded"]
        avoid = " or ".join(self.avoid).replace("_", " ")
        for_all = f" for {self.state.quantity}" if self.state.quantity > 1 else ""
        reasons = {
            "ALLERGEN_CONFLICT": f"contains {avoid}, which you avoid",
            "DIET_CONFLICT": "does not suit your diet",
            "OVER_PRICE": f"costs more than your {rupees(self.state.max_total or 0)} limit{for_all}",
            "TOO_SLOW": f"takes longer than {self.state.max_eta_minutes} minutes",
            "TOO_SPICY": "is spicier than you asked for",
            "NOT_SPICY_ENOUGH": "is milder than you asked for",
            "RESTAURANT_CLOSED": "comes from a restaurant that is closed",
            "LOW_RATING": "is from a lower-rated restaurant",
        }
        if not excluded:
            what = f"{wanted} restaurant" if self.state.cuisine else wanted
            return f"There is no {what} on Twiggy in {data['city']} right now."
        main = max(excluded, key=lambda code: (code in ("ALLERGEN_CONFLICT", "DIET_CONFLICT"), excluded[code]))
        return f"Every {wanted} option in {data['city']} {reasons[main]}, so I won't suggest it."

    async def _alternatives(self) -> list[Option]:
        """Drop the words that clash, then single words, then the dish altogether. Limits always stay."""
        words = self.state.query.split()
        safe_words = [w for w in words if NAME_IMPLIES.get(w) not in self.avoid]
        attempts = [" ".join(safe_words)] if len(safe_words) < len(words) else []
        attempts += [w for w in reversed(words) if w != self.state.query]
        if MEATS & set(words):
            attempts = [*attempts[:1], "chicken"]
        for query in dict.fromkeys([*attempts[:2], ""]):
            if found := await self._search(query, None):
                self.state.query, self.state.cuisine = query, None  # "something faster" now refines these
                return found
        return []

    # --- choosing and editing ---------------------------------------------------------------

    async def choose(self, option: Option, others: list[Option] | None = None) -> str:
        """Put a dish in the cart and preview it. Nothing is ordered."""
        state = self.state
        state.shown = [option, *(others or [])]
        cart = (await self.box.call("view_cart")).data
        mode = "add"
        if cart["items"] and cart["restaurant_id"] != option.restaurant_id:
            state.offer = Offer(dish_id=option.dish_id, quantity=state.quantity, mode="replace_cart")
            return (
                f"I found {describe(option)}. Your cart has dishes from {cart['restaurant_name']}, and one order "
                f"goes to one restaurant. Shall I clear the cart and add this instead?"
            )
        if any(item["dish_id"] == option.dish_id for item in cart["items"]):
            mode = "set"
        added = await self.box.call("add_to_cart", dish_id=option.dish_id, quantity=state.quantity, mode=mode)
        if not added.ok:
            return added.message
        note = f"\n\nYou could also have {', or '.join(describe(o) for o in others)}." if others else ""
        return await self.preview(f"I picked {option.name} from {option.restaurant}.") + note

    async def preview(self, intro: str) -> str:
        preview = await self.box.call("preview_order", **self.state.limits())
        if not preview.ok:
            return f"{intro} But I can't take it further: {preview.message} Tell me what to change."
        data = preview.data
        items = ", ".join(f"{i['quantity']} × {i['name']}" for i in data["items"])
        text = (
            f"{intro} {items}: {rupees(data['total'])} in total, about {data['eta_minutes']} min to "
            f"{data['delivery_address']}."
        )
        if data["second_confirmation_reasons"]:
            text += f" {' '.join(data['second_confirmation_reasons'])} I will ask you twice before ordering."
        return f"{text} Nothing is ordered yet. Shall I place it?"

    async def _on_pick(self) -> str:
        said, state = self.said, self.state
        state.quantity = said.quantity or state.quantity
        if said.dish_id:
            known = next((o for o in state.shown if o.dish_id == said.dish_id), None)
            if known:
                return await self.choose(known)
            added = await self.box.call("add_to_cart", dish_id=said.dish_id, quantity=state.quantity)
            return await self.preview("Added.") if added.ok else added.message
        if said.pick and said.pick <= len(state.shown):
            return await self.choose(state.shown[said.pick - 1])
        return "I am not sure which one you mean. Could you name the dish?"

    async def _cart_items(self) -> list[dict[str, Any]]:
        return (await self.box.call("view_cart")).data["items"]

    async def _find_in_cart(self, words: str) -> tuple[dict[str, Any] | None, str]:
        """The one cart line the words point at, or a question to ask."""
        items = await self._cart_items()
        if not items:
            return None, "Your cart is empty, so there is nothing to change yet. What would you like to order?"
        matches = [i for i in items if all(w in i["name"].lower() for w in words.split())]
        if len(matches) == 1:
            return matches[0], ""
        names = ", ".join(i["name"] for i in items)
        return None, f"Which dish do you mean? Your cart has {names}."

    async def _on_quantity(self) -> str:
        item, question = await self._find_in_cart("")
        if item is None:
            return question
        self.state.quantity = (self.said.quantity or 1) + (item["quantity"] if self.said.more else 0)
        changed = await self.box.call("add_to_cart", dish_id=item["dish_id"], quantity=self.state.quantity, mode="set")
        return await self.preview(f"Changed to {self.state.quantity}.") if changed.ok else changed.message

    async def _on_remove(self) -> str:
        item, question = await self._find_in_cart(self.said.target)
        if item is None:
            return question
        cart = await self.box.call("add_to_cart", dish_id=item["dish_id"], quantity=0, mode="set")
        if not cart.data["items"]:
            return f"Removed {item['name']}. Your cart is empty now. What would you like instead?"
        return await self.preview(f"Removed {item['name']}.")

    async def _on_swap(self) -> str:
        """Replace one dish with another from the same restaurant, so the rest of the cart survives."""
        said, state = self.said, self.state
        old, question = await self._find_in_cart(said.target)
        if old is None:
            return question
        cart = (await self.box.call("view_cart")).data
        menu = (await self.box.call("get_menu", restaurant_id=cart["restaurant_id"])).data
        current = next(d for d in menu["dishes"] if d["id"] == old["dish_id"])
        better: dict[str, Callable[[dict[str, Any]], bool]] = {
            "cheaper": lambda d: d["price"] < current["price"],
            "faster": lambda d: d["eta_minutes"] < current["eta_minutes"],
            "milder": lambda d: d["spice_level"] < current["spice_level"],
            "spicier": lambda d: d["spice_level"] > current["spice_level"],
        }
        keep = better.get(said.relative or "", lambda d: True)
        candidates = [
            d
            for d in menu["dishes"]
            if d["allowed"]
            and d["id"] != old["dish_id"]
            and keep(d)
            and all(w in d["name"].lower() for w in said.query.split())
            and not set(d["allergens"]) & set(self.avoid)
        ]
        if not candidates:
            return f"{cart['restaurant_name']} has nothing that fits that swap, so I left your cart as it was."
        # Prefer a dish that shares a word with the old one: paneer for paneer, biryani for biryani.
        old_words = set(old["name"].lower().split())
        best = max(candidates, key=lambda d: (len(old_words & set(d["name"].lower().split())), d["rating"]))
        added = await self.box.call("add_to_cart", dish_id=best["id"], quantity=old["quantity"])
        if not added.ok:
            return added.message
        await self.box.call("add_to_cart", dish_id=old["dish_id"], quantity=0, mode="set")
        state.shown = options_from(menu["restaurant"], [best])
        state.min_spice = state.max_spice = None
        spice = (
            f" (spice {best['spice_level']} instead of {current['spice_level']})" if said.relative == "milder" else ""
        )
        return await self.preview(f"Swapped {old['name']} for {best['name']}{spice}.")

    # --- cart, order, small talk ------------------------------------------------------------

    async def _on_cart(self) -> str:
        items = await self._cart_items()
        if not items:
            return "Your cart is empty. What would you like to order?"
        return await self.preview("Here is your cart.")

    _on_checkout = _on_cart

    async def _on_clear(self) -> str:
        items = await self._cart_items()
        for item in items:
            await self.box.call("add_to_cart", dish_id=item["dish_id"], quantity=0, mode="set")
        return "Your cart is empty now. What would you like?" if items else "Your cart is already empty."

    async def _on_usual(self) -> str:
        usual = (await self.box.call("search_restaurants", limit=1)).data["usual_dishes"]
        if not usual:
            return "I don't know your usual yet. Once you order a dish twice, I will. What would you like today?"
        self.state.quantity = self.said.quantity or 1
        options = [option_from_usual(d) for d in usual]
        return await self.choose(options[0], others=options[1:3])

    async def _on_suggest(self) -> str:
        """Three different dishes that suit the meal the user named, or this time of day."""
        meal = self.said.meal or meal_at(india_now())
        self.state.query, self.state.cuisine, self.state.ordering = "", None, False
        self.state.quantity = self.said.quantity or 1
        ideas: list[Option] = []
        for kind in sorted(SUITS[meal]):
            if found := await self._search(kind, None):
                ideas.append(found[0])
        if not ideas:
            return CLARIFY
        ideas.sort(key=lambda o: o.rating, reverse=True)
        self.state.shown = self.box.found = ideas[:3]
        return f"For {meal}, these are good right now:\n{listing(self.state.shown)}\nWant one of these?"

    async def _on_track(self) -> str:
        result = await self.box.call("track_order", order_id=self.said.order_id)
        if not result.ok:
            return result.message
        order = result.data
        status = order["status"].replace("_", " ").lower()
        where = f"Order {order['order_id']} from {order['restaurant_name']} is {status}."
        if status in ("delivered", "cancelled"):
            return where
        return f"{where} The estimate was about {order['eta_minutes']} minutes from ordering."

    async def _on_cancel(self) -> str:
        state = self.state
        if self.had_preview and not self.said.order_id:
            earlier = f" Your earlier order {state.last_order_id} is not affected." if state.last_order_id else ""
            return f"Okay, nothing was ordered. Your cart is still here if you want to change it.{earlier}"
        order_id = self.said.order_id or state.last_order_id
        if order_id is None:
            latest = await self.box.call("track_order")
            if not latest.ok:
                return latest.message
            order_id = latest.data["order_id"]
        result: ToolResult = await self.box.call("cancel_order", order_id=order_id)
        return f"Order {order_id} is cancelled." if result.ok else result.message

    async def _on_decline(self) -> str:
        return "Okay, I have not ordered anything. Tell me what you would like to change."

    async def _on_confirm(self) -> str:
        """A yes with nothing waiting for one. (A yes to a preview never gets here.)"""
        if len(self.state.shown) == 1:
            return await self.choose(self.state.shown[0])
        if self.state.shown:
            return "Which one? Tell me the number or the name."
        if self.state.last_order_id:
            return "Nothing is waiting for your yes. What would you like next?"
        return CLARIFY

    async def _on_greet(self) -> str:
        return (
            "Hi, I'm Genie. Tell me what you feel like eating and any limits, like “spicy, under ₹300, in 30 minutes”."
        )

    async def _on_thanks(self) -> str:
        return "You're welcome! Tell me when you want something else."

    async def _on_unclear(self) -> str:
        if self.had_preview:  # "sounds good" is not clear enough to spend money on
            return await self.preview("I only order on a clear “yes”.")
        return CLARIFY
