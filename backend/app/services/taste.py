"""Preference memory: what the user orders often, worked out from their own orders.

Nothing extra is stored. It nudges ranking and answers "my usual". It never filters, and the user can switch it off.
"""

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models import Order, OrderEvent, OrderItem, Profile, Restaurant, utcnow

MIN_ORDERS = 2  # one order is an accident, two is a habit
RATING_BOOST = 0.3  # in stars: enough to break near-ties, not enough to push a poor dish up


def _cancelled() -> Select[str]:
    return select(OrderEvent.order_id).where(OrderEvent.status == "CANCELLED", OrderEvent.at <= utcnow())


def usual_dish_ids(db: Session, profile: Profile) -> list[str]:
    """Dishes that were in at least two orders, most often first. The caller still checks each against the rules."""
    if not profile.use_order_history:
        return []
    rows = db.execute(
        select(OrderItem.dish_id)
        .join(Order, Order.id == OrderItem.order_id)
        .where(Order.user_id == profile.user_id, Order.id.not_in(_cancelled()))
        .group_by(OrderItem.dish_id)
        .having(func.count() >= MIN_ORDERS)
        .order_by(func.count().desc(), func.max(Order.placed_at).desc())
        .limit(6)
    )
    return list(rows.scalars())


def usual_cuisines(db: Session, profile: Profile) -> list[str]:
    if not profile.use_order_history:
        return []
    rows = db.execute(
        select(Restaurant.cuisine)
        .join(Order, Order.restaurant_id == Restaurant.id)
        .where(Order.user_id == profile.user_id, Order.id.not_in(_cancelled()))
        .group_by(Restaurant.cuisine)
        .having(func.count() >= MIN_ORDERS)
        .order_by(func.count().desc(), Restaurant.cuisine)
        .limit(2)
    )
    return list(rows.scalars())
