"""Pure rules: diet, allergens, money, distance. No database needed."""

from dataclasses import dataclass, field
from datetime import datetime

import pytest

from app import geo
from app.errors import DomainError
from app.guardrails import check_dish, normalize_allergens, normalize_diet
from app.money import to_paise, to_rupees
from app.services.rules import INDIA, within_open_hours


@dataclass
class FakeDish:
    name: str = "Dish"
    veg_type: str = "veg"
    jain_friendly: bool = False
    allergens: list[str] = field(default_factory=list)


# Every diet against every kind of dish in the dataset, plus a label we have never seen.
@pytest.mark.parametrize(
    ("veg_type", "jain", "allowed_for"),
    [
        ("veg", True, {"veg", "jain", "eggetarian", "nonveg"}),
        ("veg", False, {"veg", "eggetarian", "nonveg"}),
        ("egg", False, {"eggetarian", "nonveg"}),
        ("nonveg", False, {"nonveg"}),
        ("mystery", True, set()),
    ],
)
@pytest.mark.parametrize("diet", ["veg", "jain", "eggetarian", "nonveg"])
def test_diet_matrix(diet, veg_type, jain, allowed_for):
    problems = check_dish(FakeDish(veg_type=veg_type, jain_friendly=jain), [diet], [])
    assert (not problems) == (diet in allowed_for)


@pytest.mark.parametrize(
    ("said", "labels"),
    [
        ("peanut", ["peanut"]),
        ("Peanuts", ["peanut"]),
        ("groundnuts", ["peanut"]),
        ("Moongphali", ["peanut"]),
        ("Tree Nuts", ["tree_nut"]),
        ("tree-nut", ["tree_nut"]),
        ("cashews", ["tree_nut"]),
        ("nuts", ["peanut", "tree_nut"]),
        ("lactose", ["dairy"]),
        ("prawns", ["shellfish"]),
        ("seafood", ["fish", "shellfish"]),
        ("soya", ["soy"]),
        ("eggs", ["egg"]),
    ],
)
def test_allergen_aliases(said, labels):
    assert normalize_allergens([said]) == labels


def test_unknown_allergen_is_refused_not_ignored():
    with pytest.raises(DomainError) as error:
        normalize_allergens(["peanut", "sesame"])
    assert error.value.code == "UNSUPPORTED_ALLERGEN"


def test_dish_name_reveals_unlabelled_allergen():
    problems = check_dish(FakeDish(name="Fish Fry (Large)", veg_type="nonveg"), ["nonveg"], ["fish"])
    assert [p.code for p in problems] == ["ALLERGEN_CONFLICT"]


def test_all_stated_diets_apply_together():
    egg = FakeDish(veg_type="egg")
    assert check_dish(egg, ["nonveg", "veg"], [])
    assert not check_dish(egg, ["nonveg", "eggetarian"], [])


def test_diet_aliases():
    assert normalize_diet(" Vegetarian ") == "veg"
    assert normalize_diet("non-veg") == "nonveg"
    with pytest.raises(DomainError):
        normalize_diet("carnivore")


def test_money_is_exact():
    assert to_paise(299.99) == 29_999
    assert to_paise(343) == 34_300
    assert to_rupees(34_300) == 343
    assert to_rupees(29_999) == 299.99
    for bad in ("1.001", "nan", "inf", "x"):
        with pytest.raises(DomainError):
            to_paise(bad)


def test_eta_is_prep_plus_travel_rounded_up():
    centre = geo.CITY_CENTRES["Pune"]
    assert geo.distance_km(centre, centre) == 0
    assert geo.eta_minutes(10, 0) == 10
    # 5 km * 1.3 detour / 25 km/h = 15.6 minutes, rounded up to 16
    assert geo.eta_minutes(10, 5) == 26
    # One degree of latitude is about 111 km
    assert geo.distance_km(geo.Point(18, 73), geo.Point(19, 73)) == pytest.approx(111.2, abs=0.1)


@pytest.mark.parametrize(
    ("hours", "clock", "is_open"),
    [
        ("10:00-23:00", "10:00", True),
        ("10:00-23:00", "23:00", False),
        ("18:00-02:00", "01:59", True),
        ("18:00-02:00", "02:00", False),
        ("18:00-02:00", "17:59", False),
    ],
)
def test_open_hours_wrap_past_midnight(hours, clock, is_open):
    now = datetime.fromisoformat(f"2026-12-24T{clock}:00").replace(tzinfo=INDIA)
    assert within_open_hours(hours, now) is is_open
