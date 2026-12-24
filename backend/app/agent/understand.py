"""Read limits and plain commands out of a message, without a language model.

Two things must not depend on a model's judgement: the limits a user states ("under 300, no
peanuts") and whether the user said yes. Both are read here, by rules that can be tested. The same
reading also drives the rules engine that answers when no model is configured or the provider fails.
"""

import re
from typing import Literal

from pydantic import BaseModel, Field

from app.agent.vocabulary import CUISINES, DISHES, NOISE, NUMBERS, ORDINALS, YES, YES_FILLER
from app.guardrails import ALLERGEN_ALIASES

Intent = Literal[
    "confirm",
    "decline",
    "track",
    "cancel",
    "cart",
    "checkout",
    "quantity",
    "remove",
    "swap",
    "pick",
    "greet",
    "search",
    "unclear",
]


class Understanding(BaseModel):
    intent: Intent = "unclear"
    wants_order: bool = False  # "order me", "get me", "for two": build a cart, not just suggestions
    query: str = ""  # dish or restaurant words to search for
    target: str = ""  # for remove and swap: the thing already in the cart
    quantity: int | None = None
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
    only_filler: bool = False  # "something nice", "make it two": no word that says what or where

    @property
    def states_limits(self) -> bool:
        spice_said = self.min_spice is not None or self.max_spice is not None
        said = (self.max_total, self.max_eta_minutes, self.diet, self.avoid_allergens, self.relative, self.cuisine)
        return spice_said or self.clears_limits or any(said)


# --- phrases --------------------------------------------------------------------------------

NUM = rf"(\d+|{'|'.join(NUMBERS)})"
AMOUNT = r"(?:₹|rs\.?|inr)?\s*(\d{2,6}(?:\.\d{1,2})?)\s*(?:₹|rs\b\.?|rupees?|bucks|/-)?"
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
CHECKOUT = r"\b(?:check ?out|review (?:the |my )?order|place (?:the |my )?order|preview|that'?s all|bas itna)\b"
GREETING = r"^(?:hi|hello|hey|namaste|help|what can you do)\b"

_ALLERGEN_WORDS = "|".join(sorted(ALLERGEN_ALIASES, key=len, reverse=True)).replace("tree_nut", "tree[ -]?nut")
ALLERGEN = rf"(?:{_ALLERGEN_WORDS})s?"
ALLERGEN_LIST = rf"{ALLERGEN}(?:(?:\s*,\s*|\s+(?:and|or|aur)\s+|\s+)(?:no\s+)?{ALLERGEN})*"
AVOID_PATTERNS = (
    rf"\b(?:no|without|avoid|bina|skip|minus|allerg\w* (?:to|of|from))\s+(?:any\s+)?({ALLERGEN_LIST})\b",
    rf"\b({ALLERGEN})[\s-]*(?:free|allergy|allergies|allergic|se allergy)\b",
    r"\b(egg)less\b",
)


class _Reader:
    """Takes recognised phrases out of the text one by one, so nothing is read twice."""

    def __init__(self, text: str):
        text = re.sub(r"(?<=\d),(?=\d\d)", "", text.lower().replace("’", "'"))  # 1,200 is one number
        self.text = re.sub(r"[^\w\s₹'./,-]", " ", text).strip()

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
    words = re.findall(r"[a-z']+|\d+", text.lower())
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


def _read_dish(reader: _Reader, out: Understanding) -> None:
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
    # A short unknown phrase is probably a dish we do not have ("pizza"). A long one is just chat.
    out.query = " ".join(known or (unknown if len(unknown) <= 2 else []))
    if out.query == "veg":  # "veg food" is a diet, not a dish
        out.query, out.diet = "", out.diet or "veg"


def _choose_intent(said: str, out: Understanding) -> Intent:
    if re.search(r"\bcancel\b", said):
        return "cancel"
    if out.intent in ("swap", "remove"):
        return out.intent
    if re.search(TRACK, said) and not out.query:
        return "track"
    if re.search(NO, said) and not out.query and not out.states_limits:
        return "decline"
    if re.search(CHECKOUT, said):
        return "checkout"
    if re.search(r"\b(?:cart|basket)\b", said) and not out.query and not out.dish_id:
        return "cart"
    if out.dish_id or (out.pick and not out.query):
        return "pick"
    if out.query or out.states_limits:
        return "search"
    if out.quantity:
        return "quantity"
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
    _read_dish(reader, out)
    out.wants_order = bool(re.search(WANTS_ORDER, said) or (out.quantity and out.query))
    out.intent = _choose_intent(said, out)
    return out
