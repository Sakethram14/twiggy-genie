"""Reading limits and consent out of messages."""

import re

import pytest

from app.agent.state import AgentState
from app.agent.understand import is_yes, understand
from app.agent.vocabulary import DISHES
from app.config import get_settings
from app.seed import read_dataset
from app.services.catalog import words


@pytest.mark.parametrize(
    "text",
    [
        "yes",
        "Yes!",
        "Yes, place the order.",
        "ok",
        "sure, go ahead",
        "confirm",
        "haan ji",
        "order it",
        "yes please do it",
        "yes please do",
        "kar do",
        "haan kardo",
    ],
)
def test_clear_yes(text):
    assert is_yes(text)
    assert understand(text).intent == "confirm"


@pytest.mark.parametrize(
    "text",
    [
        "",
        "no",
        "yes but make it two",
        "yes, and add a dosa",
        "don't place the order",
        "do not order it",
        "ok what else do you have",
        "yes if it is under 200",
        "maybe",
        "my order",
        "Is it ok?  Who approved this",
        "place the order at 221B Baker Street",
        "do kar do",  # Hinglish for "make it two": this once placed an order
        "do",
        "do order kar do",
        "sounds good",
    ],
)
def test_not_a_yes(text):
    assert not is_yes(text)
    assert understand(text).intent != "confirm"


@pytest.mark.parametrize(
    ("text", "amount"),
    [
        ("under 300", 300),
        ("below ₹1,200", 1200),
        ("max Rs. 250", 250),
        ("300 ke andar", 300),
        ("250 se kam", 250),
        ("my budget is 400 rupees", 400),
        ("₹99.50 only", 99.5),
        ("in under 30 minutes", None),
        ("10 idlis", None),
        ("Spice House 64", None),
    ],
)
def test_budget(text, amount):
    assert understand(text).max_total == amount


@pytest.mark.parametrize(
    ("text", "minutes"),
    [
        ("in 30 minutes", 30),
        ("within 45 min", 45),
        ("20 mins", 20),
        ("30 minute ke andar", 30),
        ("half an hour", 30),
        ("under 300", None),
    ],
)
def test_time_limit(text, minutes):
    assert understand(text).max_eta_minutes == minutes


@pytest.mark.parametrize(
    ("text", "labels"),
    [
        ("no peanuts", ["peanut"]),
        ("I am allergic to soy", ["soy"]),
        ("without dairy or eggs", ["dairy", "egg"]),
        ("gluten free please", ["gluten"]),
        ("nut-free", ["peanut", "tree_nut"]),
        ("eggless cake", ["egg"]),
        ("no nuts, prawns and milk", ["dairy", "peanut", "shellfish", "tree_nut"]),
        ("tree nut allergy", ["tree_nut"]),
        ("vegan", ["dairy", "egg"]),
        ("prawn curry", []),
        ("paneer tikka", []),
    ],
)
def test_allergens(text, labels):
    assert understand(text).avoid_allergens == labels


@pytest.mark.parametrize("text", ["clear the limits", "no budget limit", "forget the budget", "any price is fine"])
def test_limits_can_be_cleared_but_never_diet_or_allergens(text):
    state = AgentState(max_total=300, max_eta_minutes=30, max_spice=1, diet="jain", avoid_allergens=["peanut"])
    state.remember_limits(understand(text))
    assert state.limits() == {"diet": "jain", "avoid_allergens": ["peanut"]}
    assert state.max_spice is None


def test_an_allergen_we_cannot_check_is_reported():
    assert understand("I'm allergic to sesame").unknown_allergens == ["sesame"]


@pytest.mark.parametrize(
    ("text", "intent"),
    [
        ("Make it two.", "quantity"),
        ("Swap the paneer for something less spicy.", "swap"),
        ("Paneer hatao aur kam spicy kuch add karo.", "swap"),
        ("Only show Jain-friendly options.", "search"),
        ("Actually, keep it under ₹250.", "search"),
        ("Can you find something faster?", "search"),
        ("Where is my order?", "track"),
        ("Order kitni der mein aayega?", "track"),
        ("300 ke andar kuch spicy vegetarian dikhao.", "search"),
        ("remove the dosa", "remove"),
        ("cancel my order", "cancel"),
        ("what's in my cart", "cart"),
        ("the second one", "pick"),
        ("something nice", "unclear"),
        ("hello", "greet"),
        ("no", "decline"),
        ("checkout", "checkout"),
    ],
)
def test_intents(text, intent):
    assert understand(text).intent == intent


def test_official_example_is_read_completely():
    said = understand("Order something spicy under ₹300 that arrives in 30 minutes, no peanuts, I'm vegetarian.")
    assert said.model_dump(include={"max_total", "max_eta_minutes", "min_spice", "diet", "avoid_allergens"}) == {
        "max_total": 300,
        "max_eta_minutes": 30,
        "min_spice": 3,
        "diet": "veg",
        "avoid_allergens": ["peanut"],
    }
    assert said.wants_order and not said.query


def test_vocabulary_covers_every_dish_in_the_dataset():
    _, dishes = read_dataset(get_settings().dataset_dir)
    sizes = {"combo", "large", "regular", "special"}
    in_data = {w for d in dishes for w in words(d["name"]) if re.fullmatch("[a-z]+", w)} - sizes
    assert in_data == set(DISHES)


@pytest.mark.parametrize(
    ("text", "total", "quantity"),
    [
        ("under two fifty", 250, None),
        ("something under three hundred", 300, None),
        ("two hundred and fifty max", 250, None),
        ("dhai sau ke andar", 250, None),
        ("teen sau tak", 300, None),
        ("under one thousand two hundred", 1200, None),
        ("two masala dosas under six hundred", 600, 2),
        ("do masala dosa 500 ke andar", 500, 2),
        ("make it two", None, 2),
        ("do kar do", None, 2),
        ("do you have dosa", None, None),
    ],
)
def test_amounts_said_aloud(text, total, quantity):
    """Voice input spells numbers out. "Under two fifty" was once read as a quantity of two and no limit."""
    said = understand(text)
    assert (said.max_total, said.quantity) == (total, quantity)


def test_minutes_said_aloud():
    assert understand("anything in twenty five minutes").max_eta_minutes == 25


@pytest.mark.parametrize(
    ("text", "intent"),
    [
        ("clear my cart", "clear"),
        ("how much is it?", "cart"),
        ("mera order kahan hai", "track"),
        ("my usual please", "usual"),
        ("what should I eat now?", "suggest"),
        ("something for breakfast", "suggest"),
        ("surprise me", "suggest"),
        ("thanks!", "thanks"),
        ("no, the first one", "pick"),
        ("my dog ate my homework yesterday", "unclear"),
        ("do you have pizza?", "search"),
    ],
)
def test_everyday_phrases(text, intent):
    assert understand(text).intent == intent
