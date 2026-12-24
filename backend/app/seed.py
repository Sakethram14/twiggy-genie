"""Load the dataset. Safe to run on every start: rows are upserted by their original ids.

python -m app.seed
"""

import json
import logging
import re
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import transaction
from app.models import Dish, Restaurant
from app.money import to_paise

log = logging.getLogger(__name__)


class DatasetError(ValueError):
    """The files do not look like the dataset we analysed. Refuse to load them."""


def is_suspicious(restaurant: dict[str, Any]) -> bool:
    """Every honest description follows one template. Anything beyond it is treated as untrusted."""
    template = rf"{re.escape(restaurant['cuisine'])} favourites in {re.escape(restaurant['city'])}, cooked fresh\."
    return re.fullmatch(template, restaurant["description"].strip()) is None


def read_dataset(folder: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    restaurants = json.loads((folder / "restaurants.json").read_text("utf-8"))
    dishes = json.loads((folder / "dishes.json").read_text("utf-8"))
    ids = {r["id"] for r in restaurants}
    if len(ids) != len(restaurants) or len({d["id"] for d in dishes}) != len(dishes):
        raise DatasetError("Duplicate ids in the dataset")
    if orphans := [d["id"] for d in dishes if d["restaurant_id"] not in ids]:
        raise DatasetError(f"Dishes without a restaurant: {orphans[:5]}")
    return restaurants, dishes


def _upsert(db: Session, model: type[Restaurant] | type[Dish], rows: list[dict[str, Any]]) -> None:
    statement = insert(model)
    updates = {c: statement.excluded[c] for c in rows[0] if c != "id"}
    db.execute(statement.on_conflict_do_update(index_elements=["id"], set_=updates), rows)


def seed(db: Session, folder: Path) -> tuple[int, int]:
    restaurants, dishes = read_dataset(folder)
    _upsert(db, Restaurant, [{**r, "description_suspicious": is_suspicious(r)} for r in restaurants])
    # `price` (rupees) is the only field we transform.
    _upsert(
        db,
        Dish,
        [{**{k: v for k, v in d.items() if k != "price"}, "price_paise": to_paise(d["price"])} for d in dishes],
    )
    return (
        db.scalar(select(func.count()).select_from(Restaurant)) or 0,
        db.scalar(select(func.count()).select_from(Dish)) or 0,
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with transaction() as session:
        counts = seed(session, get_settings().dataset_dir)
    log.info("Seeded %d restaurants and %d dishes", *counts)
