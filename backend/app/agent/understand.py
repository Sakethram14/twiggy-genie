"""Read limits and plain commands out of a message, without a language model.

Two things must not depend on a model's judgement: the limits a user states ("under 300, no
peanuts") and whether the user said yes. Both are read here, by rules that can be tested. The same
reading also drives the rules engine that answers when no model is configured or the provider fails.
"""

import re
from typing import Literal

from pydantic import BaseModel, Field

from app.agent.vocabulary import (
    CUISINES,
    DISHES,
    HUNDREDS,
    NOISE,
    NUMBERS,
    ORDINALS,
    TENS,
    YES,
    YES_FILLER,
)
from app.guardrails import ALLERGEN_ALIASES

Intent = Literal[
    "confirm",
    "decline",
    "track",
    "cancel",
    "cart",
    "clear",
    "checkout",
    "quantity",
    "remove",
    "swap",
    "pick",
    "usual",
    "suggest",
    "greet",
    "thanks",
    "search",
    "unclear",
]


class Understanding(BaseModel):
    intent: Intent = "unclear"
    wants_order: bool = False  # "order me", "get me", "for two": build a cart, not just suggestions
    query: str = ""  # dish or restaurant words to search for
    target: str = ""  # for remove and swap: the thing already in the cart
    quantity: int | None = None
    more: bool = False  # "one more": add to what is there instead of replacing it
    pick: int | None = None  # "the second one"
    dish_id: str | None = None
    order_id: str | None = None
    cuisine: str | None = None
    max_total: float | None = None
    max_eta_minutes: int | None = None
    min_spice: int | None = None
    max_spice: int | None = None
    diet: str | None = None
    avoid_allergens: list[str] = Field(default_factory=list)
    unknown_allergens: list[str] = Field(default_factory=list)  # stated, but the data cannot check them
    relative: Literal["cheaper", "faster", "milder", "spicier"] | None = None
    clears_limits: bool = False  # "no budget limit": drops budget, time and spice, never diet or allergens
    meal: str | None = None  # "something for breakfast"
    only_filler: bool = False  # "something nice", "make it two": no word that says what or where

    @property
    def states_limits(self) -> bool:
        spice_said = self.min_spice is not None or self.max_spice is not None
        said = (self.max_total, self.max_eta_minutes, self.diet, self.avoid_allergens, self.relative, self.cuisine)
        return spice_said or self.clears_limits or any(said)


# --- phrases --------------------------------------------------------------------------------

NUM = rf"(\d+|{'|'.join(NUMBERS)})"
AMOUNT = r"(?:₹|rs\.?|inr)?\s*(\d{2,6}(?:\.\d{1,2})?)\s*(?:₹|rs\b\.?|rupees?|rupaye|bucks|/-)?"
AT_MOST = r"under|below|within|less than|up ?to|at most|not more than|cheaper than|max(?:imum)?|budget(?: is| of)?"
TOTAL_PATTERNS = (
    rf"\b(?:{AT_MOST})\s*{AMOUNT}",  # under 300, max ₹250
    rf"{AMOUNT}\s*(?:ke andar|ke neeche|tak|se kam|or less|max|budget)\b",  # 300 ke andar
    r"(?:₹|\brs\.?|\binr)\s*(\d{2,6}(?:\.\d{1,2})?)",  # ₹300
)
MINUTES = (
    r"(?:\b(?:within|in|under|below|less than|max|by)\s+)?(\d{1,3})\s*(?:minutes?|mins?)\b(?:\s*(?:mein|ke andar|tak))?"
)
QUANTITY_PATTERNS = (
    rf"\bmake (?:it|that|them)\s+{NUM}\b",
    rf"\b{NUM} kar\b",  # "do kar do"
    rf"\bfor {NUM}\b",
    rf"\b{NUM}\s*(?:x|plates?|portions?|servings?|pieces?|of (?:them|those|it|these))\b",
    r"\bx\s*(\d+)\b",
    rf"\b{NUM}\b(?=\s+[a-z])",  # 10 paneer biryanis
)
CLEAR = r"\b(?:no|any|clear|remove|forget|drop) (?:the |my )?(?:(?:budget|price|time) limits?|budget|price|limits?)\b"
# Names look like "Spice House 64".
RESTAURANT = r"\b[a-z]+ (?:cafe|co|corner|darbar|express|house|hub|junction|kitchen|point) \d{1,3}\b"
NO = r"^(?:no|nope|nah|nahi|nahin|don'?t|do not|stop|not now|never ?mind|mat karo|leave it|wait)\b"
WANTS_ORDER = r"\b(?:order|get me|i want|i'll have|i will have|bring me|buy|book|mangao|mangwao|chahiye|add)\b"
TRACK = r"\b(?:track|where(?:'s| is)|status|kahan|kitni der|how long)\b"
CART = r"\b(?:cart|basket|how much|cost|total|kitne ka|kitna hua)\b"
EMPTY_CART = r"\b(?:clear|empty|reset)\b.*\b(?:cart|basket|everything)\b|\bstart (?:over|again)\b|\bremove everything\b"
USUAL = r"\b(?:my|the|your) usual\b|\bsame as (?:last time|usual|before)\b|\bwahi (?:wala|phir se)\b"
SUGGEST = (
    r"\bwhat (?:should|can|do) (?:i|we) (?:eat|have|order|get)\b"
    r"|\b(?:suggest|recommend|ideas?|surprise me)\b|\bkya kha\w+\b"
)
MEAL = r"\b(breakfast|lunch|snacks?|dinner|late night)\b"
ASKS_FOR = r"\b(?:have|got|any|serve|find|show|search|milega|hai kya)\b"  # "do you have pizza?"
CHECKOUT = r"\b(?:check ?out|review (?:the |my )?order|place (?:the |my )?order|preview|that'?s all|bas itna)\b"
GREETING = r"^(?:hi|hello|hey|namaste|help|what can you do|who are you)\b"
THANKS = r"^(?:thanks?|thank you|shukriya|dhanyavaad|great|perfect|nice|cool|awesome)\b"

_ALLERGEN_WORDS = "|".join(sorted(ALLERGEN_ALIASES, key=len, reverse=True)).replace("tree_nut", "tree[ -]?nut")
ALLERGEN = rf"(?:{_ALLERGEN_WORDS})s?"
ALLERGEN_LIST = rf"{ALLERGEN}(?:(?:\s*,\s*|\s+(?:and|or|aur)\s+|\s+)(?:no\s+)?{ALLERGEN})*"
AVOID_PATTERNS = (
    rf"\b(?:no|without|avoid|bina|skip|minus|allerg\w* (?:to|of|from))\s+(?:any\s+)?({ALLERGEN_LIST})\b",
    rf"\b({ALLERGEN})[\s-]*(?:free|allergy|allergies|allergic|se allergy)\b",
    r"\b(egg)less\b",
)


def numbers_to_digits(text: str) -> str:
    """Write amounts said aloud as digits, so "under two fifty" is a budget and not a quantity of two.

    Single words up to ten stay as they are ("make it two"): the patterns above read those.
    """
    units, tens = "|".join(NUMBERS), "|".join(TENS)

    def value(word: str | None) -> int:
        return 0 if not word else int(word) if word.isdigit() else NUMBERS.get(word) or TENS[word]

    def hundreds(m: re.Match[str]) -> str:
        times = HUNDREDS.get(m[1] or "") or value(m[1]) or 1
        return str(int(times * 100) + value(m[2]))

    text = re.sub(rf"\b({tens})[ -]({units})\b", lambda m: str(TENS[m[1]] + NUMBERS[m[2]]), text)
    text = re.sub(
        rf"\b(?:({units}|{'|'.join(HUNDREDS)}|\d) |a )?(?:hundred|sau)\b(?: (?:and )?({tens}|\d\d)\b)?", hundreds, text
    )
    text = re.sub(rf"\b({units}) ({tens}|\d\d)\b", lambda m: str(NUMBERS[m[1]] * 100 + value(m[2])), text)
    text = re.sub(
        rf"\b(?:({units}|\d+) |a )?(?:thousand|hazaa?r)\b(?: (\d{{3}})\b)?",
        lambda m: str((value(m[1]) or 1) * 1000 + value(m[2])),
        text,
    )
    text = re.sub(rf"\b({tens})\b", lambda m: str(TENS[m[1]]), text)
    # "do" is two before a dish, a portion word or "kar" ("do kar do" is "make it two").
    return re.sub(rf"\bdo (?=(?:kar|plates?|portions?|{'|'.join(DISHES)})s?\b)", "2 ", text)


class _Reader:
    """Takes recognised phrases out of the text one by one, so nothing is read twice."""

    def __init__(self, text: str):
        text = re.sub(r"(?<=\d),(?=\d\d)", "", text.lower().replace("’", "'"))  # 1,200 is one number
        self.text = numbers_to_digits(re.sub(r"[^\w\s₹'./,-]", " ", text).strip())

    def take(self, *patterns: str) -> re.Match[str] | None:
        for pattern in patterns:
            if match := re.search(pattern, self.text):
                self.text = f"{self.text[: match.start()]} {self.text[match.end() :]}"
                return match
        return None


def to_number(word: str) -> int:
    return int(word) if word.isdigit() else NUMBERS[word]


def singular(word: str) -> str:
    return word.removesuffix("s") if len(word) > 3 else word


def is_yes(text: str) -> bool:
    """True only when the whole message is a yes. "Yes but make it two" is not."""
    if re.fullmatch(
        r"(?:please )?(?:order|book) (?:it|this|that|karo|kardo|kar do)(?: now)?(?: please)?\W*", text.lower()
    ):
        return True
    text = re.sub(r"\b(?:please do(?: it)?|do it|kar ?do)\b", "yes", text.lower())
    words = re.findall(r"[a-z']+|\d+", text)
    return all(w in YES | YES_FILLER for w in words) and any(w in YES for w in words)


# --- readers, in the order they run ---------------------------------------------------------


def _read_ids(reader: _Reader, out: Understanding) -> None:
    if match := reader.take(r"\btwg-[0-9a-f]{10}\b"):
        out.order_id = match[0].upper()
    if match := reader.take(r"\bd\d{4}\b"):
        out.dish_id = match[0].upper()


def _read_allergens(reader: _Reader, out: Understanding) -> None:
    """'no peanuts', 'without dairy or egg', 'allergic to soy', 'gluten free', 'eggless'."""
    labels: set[str] = set()
    while match := reader.take(*AVOID_PATTERNS):
        for word in re.findall(ALLERGEN, match[1]):
            key = re.sub(r"[ -]", "_", word)
            labels |= ALLERGEN_ALIASES.get(key) or ALLERGEN_ALIASES[key.removesuffix("s")]
    while match := reader.take(r"\ballerg\w* (?:to|of|from) (?:the )?([a-z]+)"):
        out.unknown_allergens.append(match[1])
    if reader.take(r"\bvegan\b"):  # the data has no vegan label; this is the closest rule it supports
        out.diet = "veg"
        labels |= {"dairy", "egg"}
    out.avoid_allergens = sorted(labels)


def _read_limits(reader: _Reader, out: Understanding) -> None:
    out.clears_limits = reader.take(CLEAR) is not None
    if match := reader.take(MINUTES):  # before money, so "under 30 minutes" is not read as ₹30
        out.max_eta_minutes = max(1, int(match[1]))
    elif reader.take(r"\bhalf an? hour\b", r"\baadhe ghante\b"):
        out.max_eta_minutes = 30
    if match := reader.take(*TOTAL_PATTERNS):
        out.max_total = float(match[1])

    if reader.take(r"\bjain\b"):
        out.diet = "jain"
    elif reader.take(r"\bnon[\s-]?veg(?:etarian)?\b"):
        out.diet = "nonveg"
    elif reader.take(r"\b(?:pure[\s-]?veg|vegetarian|shakahari|veg only|only veg|(?:i am|i'm) veg)\b"):
        out.diet = "veg"

    if reader.take(r"\b(?:less|not (?:so|too|very)|not|kam) (?:spicy|hot|teekha)\b", r"\bmilder\b"):
        out.relative, out.max_spice = "milder", 1
    elif reader.take(r"\b(?:mild|light|halka|non[\s-]?spicy)\b"):
        out.max_spice = 1
    elif reader.take(r"\b(?:spicier|(?:more|zyada) (?:spicy|teekha))\b"):
        out.relative, out.min_spice = "spicier", 3
    elif reader.take(r"\b(?:spicy|teekha)\b"):
        out.min_spice = 3

    if reader.take(r"\b(?:cheaper|less expensive|sasta)\b"):
        out.relative = "cheaper"
    elif reader.take(r"\b(?:faster|quicker|sooner|jaldi)\b"):
        out.relative = "faster"


def _read_edit(reader: _Reader, out: Understanding) -> None:
    """Swap and remove name something already in the cart, so read them before the dish search words."""
    old = r"(?P<old>.*?)"
    if match := reader.take(
        rf"\b(?:swap|replace|change|switch)\b\s*{old}\s*\b(?:for|with|to|by)\b", rf"^{old}\s+hatao\s+aur\b"
    ):
        out.intent = "swap"
    elif match := reader.take(r"\b(?:remove|delete|drop|take (?:off|out))\b\s*(?P<old>.*)$", rf"^{old}\s+hatao\b"):
        out.intent = "remove"
    if match:
        out.target = " ".join(singular(w) for w in re.findall(r"[a-z]+", match["old"]) if w not in NOISE)


def _read_dish(reader: _Reader, out: Understanding, said: str) -> None:
    restaurant = re.search(RESTAURANT, reader.text)
    if restaurant:
        out.query = restaurant[0]
        reader.take(RESTAURANT)
    elif match := reader.take(rf"\b({'|'.join(sorted(CUISINES, key=len, reverse=True))})\b"):
        out.cuisine = CUISINES[match[1]]

    if match := re.search(rf"\b({'|'.join(ORDINALS)})\b", reader.text):
        out.pick = ORDINALS[match[1]]
    elif match := re.search(r"^(?:add )?(?:option |number )?([1-9])$", reader.text.strip()):
        out.pick = int(match[1])
    elif match := reader.take(*QUANTITY_PATTERNS):
        out.quantity = to_number(match[1])

    if out.query:
        return
    words = [singular(w) for w in re.findall(r"[a-z]+", reader.text) if w not in NOISE]
    out.only_filler = all(len(w) == 1 for w in words)  # the m of "I'm" says nothing either
    known = [w for w in words if w in DISHES]
    unknown = [w for w in words if w not in DISHES and w not in ORDINALS and len(w) > 2]
    # Unknown words are a dish we do not have ("pizza") when the user asks for something or says little else.
    # In a longer sentence they are just chat.
    asking = re.search(f"{WANTS_ORDER}|{ASKS_FOR}", said) or len(re.findall(r"\w+", said)) <= 3
    out.query = " ".join(known or (unknown if asking and len(unknown) <= 2 else []))
    if out.query == "veg":  # "veg food" is a diet, not a dish
        out.query, out.diet = "", out.diet or "veg"


def _read_meal(said: str, out: Understanding) -> None:
    if match := re.search(MEAL, said):
        out.meal = "snacks" if match[1].startswith("snack") else match[1]


def _choose_intent(said: str, out: Understanding) -> Intent:
    if re.search(r"\bcancel\b", said):
        return "cancel"
    if re.search(EMPTY_CART, said):
        return "clear"
    if out.intent in ("swap", "remove"):
        return out.intent
    if re.search(TRACK, said) and not out.query:
        return "track"
    if re.search(NO, said) and not (out.query or out.pick or out.quantity or out.states_limits):
        return "decline"
    if re.search(CHECKOUT, said):
        return "checkout"
    if re.search(CART, said) and not (out.query or out.dish_id or out.states_limits):
        return "cart"
    if re.search(USUAL, said) and not out.query:
        return "usual"
    if (out.meal or re.search(SUGGEST, said)) and not (out.query or out.dish_id or out.pick or out.states_limits):
        return "suggest"
    if out.dish_id or (out.pick and not out.query):
        return "pick"
    if out.query or out.states_limits:
        return "search"
    if out.quantity:
        return "quantity"
    if re.search(THANKS, said):
        return "thanks"
    return "greet" if re.search(GREETING, said) else "unclear"


def understand(text: str) -> Understanding:
    if is_yes(text):
        return Understanding(intent="confirm")
    reader, out = _Reader(text), Understanding()
    said = reader.text
    _read_ids(reader, out)
    _read_allergens(reader, out)
    _read_limits(reader, out)
    _read_edit(reader, out)
    _read_dish(reader, out, said)
    _read_meal(said, out)
    out.more = bool(out.quantity and re.search(rf"\b(?:{NUM} more|{NUM} aur)\b", said))
    out.wants_order = bool(re.search(WANTS_ORDER, said) or (out.quantity and out.query))
    out.intent = _choose_intent(said, out)
    return out
