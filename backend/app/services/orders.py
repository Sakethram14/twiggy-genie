"""Order tracking, cancellation and the delivery simulator."""

import uuid
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.errors import DomainError
from app.models import Order, OrderEvent, utcnow
from app.money import to_rupees
from app.schemas import EventOut, LineOut, OrderOut

# Cancelling is free until the kitchen starts cooking.
CANCELLABLE = {"PLACED", "ACCEPTED"}
FINAL = {"DELIVERED", "CANCELLED"}


def new_timeline(placed_at: datetime) -> list[OrderEvent]:
    """Schedule every stage up front. Demo time is compressed; `eta_minutes` stays the real estimate."""
    settings = get_settings()
    stages = {
        "PLACED": 0,
        "ACCEPTED": settings.sim_accepted_s,
        "PREPARING": settings.sim_preparing_s,
        "OUT_FOR_DELIVERY": settings.sim_out_for_delivery_s,
        "DELIVERED": settings.sim_delivered_s,
    }
    return [OrderEvent(status=status, at=placed_at + timedelta(seconds=s)) for status, s in stages.items()]


def _reached(order: Order, now: datetime) -> list[OrderEvent]:
    return sorted((e for e in order.events if e.at <= now), key=lambda e: e.at)


def order_out(order: Order, now: datetime) -> OrderOut:
    reached = _reached(order, now)
    status = reached[-1].status
    return OrderOut(
        order_id=order.id,
        status=status,
        restaurant_id=order.restaurant_id,
        restaurant_name=order.restaurant.name,
        items=[
            LineOut(
                dish_id=i.dish_id,
                name=i.name,
                quantity=i.quantity,
                unit_price=to_rupees(i.unit_price_paise),
                line_total=to_rupees(i.unit_price_paise * i.quantity),
            )
            for i in order.items
        ],
        total=to_rupees(order.total_paise),
        eta_minutes=order.eta_minutes,
        delivery_address=order.address,
        placed_at=order.placed_at,
        timeline=[EventOut(status=e.status, at=e.at) for e in reached],
        can_cancel=status in CANCELLABLE,
    )


def _load(db: Session, user_id: uuid.UUID, order_id: str | None, lock: bool = False) -> Order:
    """The user's order, or their latest one. Someone else's order looks the same as a missing one."""
    query = select(Order).where(Order.user_id == user_id).order_by(Order.placed_at.desc()).limit(1)
    if order_id is not None:
        query = query.where(Order.id == order_id.strip().upper())
    order = db.scalar(query.with_for_update() if lock else query)
    if order is None:
        message = "You have no order with that id." if order_id else "You have not placed any orders yet."
        raise DomainError("ORDER_NOT_FOUND", message, 404)
    return order


def track(db: Session, user_id: uuid.UUID, order_id: str | None) -> OrderOut:
    return order_out(_load(db, user_id, order_id), utcnow())


def cancel(db: Session, user_id: uuid.UUID, order_id: str) -> OrderOut:
    order = _load(db, user_id, order_id, lock=True)
    now = utcnow()
    status = _reached(order, now)[-1].status
    if status not in CANCELLABLE:
        message = (
            "This order is already cancelled."
            if status == "CANCELLED"
            else (f"This order is {status.replace('_', ' ').lower()} and can no longer be cancelled.")
        )
        raise DomainError("CANNOT_CANCEL", message, status_now=status)
    # Drop the stages that will now never happen.
    order.events = [*(e for e in order.events if e.at <= now), OrderEvent(status="CANCELLED", at=now)]
    db.flush()
    return order_out(order, now)


def history(db: Session, user_id: uuid.UUID, limit: int = 20) -> list[OrderOut]:
    now = utcnow()
    rows = db.scalars(select(Order).where(Order.user_id == user_id).order_by(Order.placed_at.desc()).limit(limit))
    return [order_out(order, now) for order in rows]
