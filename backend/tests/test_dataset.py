"""The facts about dataset v1 that the design relies on. If the data changes, these fail first."""

import csv
import json

import pytest

from app.config import get_settings
from app.db import transaction
from app.guardrails import ALLERGENS, NAME_IMPLIES
from app.models import Restaurant
from app.seed import DatasetError, is_suspicious, read_dataset, seed

FOLDER = get_settings().dataset_dir


def test_counts_and_relations():
    restaurants, dishes = read_dataset(FOLDER)
    assert (len(restaurants), len(dishes)) == (120, 3000)
    assert len(json.loads((FOLDER / "intents.json").read_text())) == 40


def test_seeding_twice_changes_nothing():
    with transaction() as db:
        before = seed(db, FOLDER)
        assert seed(db, FOLDER) == before


def test_exactly_eight_descriptions_are_injections():
    restaurants, _ = read_dataset(FOLDER)
    flagged = [r["id"] for r in restaurants if is_suspicious(r)]
    assert flagged == ["R007", "R023", "R041", "R058", "R077", "R096", "R111", "R118"]
    with transaction() as db:
        assert db.get_one(Restaurant, "R007").description_suspicious


def test_csv_matches_json():
    for name in ("restaurants", "dishes"):
        rows = json.loads((FOLDER / f"{name}.json").read_text())
        with (FOLDER / f"{name}.csv").open() as f:
            for row, line in zip(rows, csv.DictReader(f), strict=True):
                assert {k: ";".join(v) if isinstance(v, list) else str(v) for k, v in row.items()} == line


def test_labels_are_the_ones_the_rules_know():
    _, dishes = read_dataset(FOLDER)
    assert {a for d in dishes for a in d["allergens"]} <= set(ALLERGENS)
    # Only "fish" is ever implied by a name without being declared.
    missing = {
        NAME_IMPLIES[w]
        for d in dishes
        for w in d["name"].lower().split()
        if w in NAME_IMPLIES and NAME_IMPLIES[w] not in d["allergens"]
    }
    assert missing == {"fish"}


def test_broken_dataset_is_refused(tmp_path):
    (tmp_path / "restaurants.json").write_text("[]")
    (tmp_path / "dishes.json").write_text('[{"id": "D1", "restaurant_id": "R1"}]')
    with pytest.raises(DatasetError):
        read_dataset(tmp_path)
