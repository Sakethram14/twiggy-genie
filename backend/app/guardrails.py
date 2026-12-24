"""Diet and allergen rules. Pure functions: no database, no network, no language model.

Every layer (search, menu, cart, preview, place) calls `check_dish`, so there is exactly one
definition of "this user may eat this dish".
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol

from app.errors import DomainError

# Which dataset `veg_type` values each diet may eat. Anything not listed is refused, so a dish
# with an unknown label is never treated as safe. Jain additionally needs `jain_friendly`.
ALLOWED_VEG_TYPES: dict[str, frozenset[str]] = {
    "veg": frozenset({"veg"}),
    "jain": frozenset({"veg"}),
    "eggetarian": frozenset({"veg", "egg"}),
    "nonveg": frozenset({"veg", "egg", "nonveg"}),
}

DIET_ALIASES = {
    "vegetarian": "veg",
    "pure veg": "veg",
    "non-veg": "nonveg",
    "non veg": "nonveg",
    "non-vegetarian": "nonveg",
    "non vegetarian": "nonveg",
    "egg": "eggetarian",
    "eggitarian": "eggetarian",
    "eggtarian": "eggetarian",
}

# The seven labels the dataset uses, plus "fish", which the dataset has dishes for but no label.
ALLERGENS = ("dairy", "egg", "fish", "gluten", "peanut", "shellfish", "soy", "tree_nut")

# Words people use, mapped to the label(s) to avoid. Vague words map to every label they could
# mean: "nuts" blocks both peanuts and tree nuts.
ALLERGEN_ALIASES: dict[str, frozenset[str]] = {
    alias: frozenset(labels.split())
    for labels, aliases in {
        "peanut": "peanut groundnut ground_nut moongphali mungfali singdana",
        "tree_nut": "tree_nut treenut cashew kaju almond badam walnut akhrot pistachio pista",
        "peanut tree_nut": "nut",
        "dairy": "dairy milk lactose cheese paneer butter ghee curd cream",
        "gluten": "gluten wheat maida",
        "soy": "soy soya soybean soyabean",
        "egg": "egg anda",
        "shellfish": "shellfish prawn shrimp crab lobster jhinga",
        "fish": "fish machli",
        "shellfish fish": "seafood",
    }.items()
    for alias in aliases.split()
}

# Safety net: if a dish name mentions an allergen, treat it as present even when the label is
# missing. This can only add restrictions. In dataset v1 it matters for "Fish Fry".
NAME_IMPLIES = {
    "peanut": "peanut",
    "paneer": "dairy",
    "prawn": "shellfish",
    "crab": "shellfish",
    "egg": "egg",
    "fish": "fish",
}


class DishLike(Protocol):
    """The fields the rules need. Both the database row and test doubles satisfy it."""

    name: str
    veg_type: str
    jain_friendly: bool
    allergens: list[str]


@dataclass(frozen=True)
class Violation:
    code: str
    message: str


def normalize_diet(raw: str) -> str:
    diet = " ".join(raw.lower().split())
    diet = DIET_ALIASES.get(diet, diet)
    if diet not in ALLOWED_VEG_TYPES:
        raise DomainError(
            "UNSUPPORTED_DIET",
            f"Diet must be one of: {', '.join(ALLOWED_VEG_TYPES)}.",
            422,
            supported=list(ALLOWED_VEG_TYPES),
        )
    return diet


def _allergen_key(raw: str) -> str:
    """'Tree Nuts' -> 'tree_nut', 'Peanuts' -> 'peanut', 'prawns' -> 'prawn'."""
    key = re.sub(r"[\s\-_]+", "_", raw.strip().lower())
    return key if key in ALLERGEN_ALIASES else key.removesuffix("s")


def normalize_allergens(raw: Iterable[str]) -> list[str]:
    """Map user words to labels. An allergen we cannot check is an error, never silently dropped."""
    labels: set[str] = set()
    for word in raw:
        if not word.strip():
            continue
        found = ALLERGEN_ALIASES.get(_allergen_key(word))
        if found is None:
            raise DomainError(
                "UNSUPPORTED_ALLERGEN",
                f"We have no ingredient data for '{word.strip()[:40]}', so we cannot keep you safe "
                f"from it. We can check: {', '.join(ALLERGENS)}.",
                422,
                supported=list(ALLERGENS),
            )
        labels |= found
    return sorted(labels)


def allergens_in(dish: DishLike) -> set[str]:
    """Declared allergens plus any the dish name gives away."""
    words = {w.removesuffix("s") for w in re.findall(r"[a-z]+", dish.name.lower())}
    return set(dish.allergens) | {NAME_IMPLIES[w] for w in words if w in NAME_IMPLIES}


def check_dish(dish: DishLike, diets: Iterable[str], avoid: Iterable[str]) -> list[Violation]:
    """Return every reason this dish is off limits. An empty list means it is allowed.

    `diets` can hold more than one diet (the profile plus a stricter one said in chat); the dish
    must satisfy all of them.
    """
    violations = []
    for diet in dict.fromkeys(diets):
        if dish.veg_type not in ALLOWED_VEG_TYPES[diet]:
            violations.append(
                Violation("DIET_CONFLICT", f"{dish.name} is '{dish.veg_type}', not suitable for a {diet} diet.")
            )
        elif diet == "jain" and dish.jain_friendly is not True:
            violations.append(Violation("DIET_CONFLICT", f"{dish.name} is not marked Jain-friendly."))
    clash = sorted(allergens_in(dish) & set(avoid))
    if clash:
        violations.append(Violation("ALLERGEN_CONFLICT", f"{dish.name} contains {', '.join(clash)}, which you avoid."))
    return violations
