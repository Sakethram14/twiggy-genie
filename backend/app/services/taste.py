"""Preference memory: what the user orders often, worked out from their own orders.

Nothing extra is stored. It only nudges ranking, it never filters, and the user can switch it off.
"""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Order, OrderEvent, Profile, Restaurant, utcnow

MIN_ORDERS = 2  # one order is an accident, two is a habit
RATING_BOOST = 0.3  # in stars: enough to break near-ties, not enough to push a poor dish up


def usual_cuisines(db: Session, profile: Profile) -> list[str]:
    if not profile.use_order_history:
        return []
    cancelled = select(OrderEvent.order_id).where(OrderEvent.status == "CANCELLED", OrderEvent.at <= utcnow())
    rows = db.execute(
        select(Restaurant.cuisine)
        .join(Order, Order.restaurant_id == Restaurant.id)
        .where(Order.user_id == profile.user_id, Order.id.not_in(cancelled))
        .group_by(Restaurant.cuisine)
        .having(func.count() >= MIN_ORDERS)
        .order_by(func.count().desc(), Restaurant.cuisine)
        .limit(2)
    )
    return list(rows.scalars())
