"""Relational schema. The database, not the browser or the model, is the source of truth."""

import uuid
from datetime import UTC, datetime
from typing import Any, ClassVar

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, func
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utcnow() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    type_annotation_map: ClassVar = {
        datetime: DateTime(timezone=True),
        dict[str, Any]: JSONB,
        list[str]: ARRAY(String),
    }


# --- people ---------------------------------------------------------------------------------


class User(Base):
    """Login identity. Users made by /api/eval/token have no email or password and cannot log in."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    email: Mapped[str | None] = mapped_column(unique=True)
    password_hash: Mapped[str | None]
    name: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Profile(Base):
    """Delivery and food preferences. Kept apart from `users` so commerce code never loads credentials."""

    __tablename__ = "profiles"
    __table_args__ = (
        CheckConstraint("diet in ('veg', 'nonveg', 'jain', 'eggetarian')", name="diet_supported"),
        CheckConstraint("budget_paise > 0", name="budget_positive"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    city: Mapped[str]
    address: Mapped[str]
    lat: Mapped[float]
    lng: Mapped[float]
    diet: Mapped[str]
    allergens: Mapped[list[str]]
    budget_paise: Mapped[int | None]
    use_order_history: Mapped[bool] = mapped_column(server_default="true")


class AccessToken(Base):
    """Opaque bearer tokens. Only a SHA-256 hash is stored, so a database leak exposes no token."""

    __tablename__ = "access_tokens"

    token_hash: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    label: Mapped[str]
    expires_at: Mapped[datetime]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class LoginAttempt(Base):
    """Recent login attempts, for slowing down password guessing across all server instances."""

    __tablename__ = "login_attempts"
    __table_args__ = (Index("ix_login_attempts_email_at", "email", "at"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    email: Mapped[str]
    at: Mapped[datetime]


# --- catalogue (seeded from the dataset, original ids kept) ----------------------------------


class Restaurant(Base):
    __tablename__ = "restaurants"

    id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    city: Mapped[str] = mapped_column(index=True)
    cuisine: Mapped[str]
    # Raw dataset text. Some of it is a prompt injection, so it is stored but never sent to a model.
    description: Mapped[str]
    description_suspicious: Mapped[bool]
    lat: Mapped[float]
    lng: Mapped[float]
    rating: Mapped[float]
    open_hours: Mapped[str]
    is_open: Mapped[bool]
    price_band: Mapped[int]


class Dish(Base):
    __tablename__ = "dishes"
    __table_args__ = (CheckConstraint("price_paise > 0", name="price_positive"),)

    id: Mapped[str] = mapped_column(primary_key=True)
    restaurant_id: Mapped[str] = mapped_column(ForeignKey("restaurants.id"), index=True)
    name: Mapped[str]
    veg_type: Mapped[str]
    jain_friendly: Mapped[bool]
    spice_level: Mapped[int]
    allergens: Mapped[list[str]]
    price_paise: Mapped[int]
    prep_minutes: Mapped[int]
    rating: Mapped[float]

    restaurant: Mapped[Restaurant] = relationship()


# --- cart and checkout ----------------------------------------------------------------------


class Cart(Base):
    """One cart per user, holding dishes from one restaurant.

    `version` goes up on every change. A confirmation remembers the version it was made for, which
    is how "the cart changed after the preview" is detected.
    """

    __tablename__ = "carts"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    restaurant_id: Mapped[str | None] = mapped_column(ForeignKey("restaurants.id"))
    version: Mapped[int] = mapped_column(default=0)

    restaurant: Mapped[Restaurant | None] = relationship()
    items: Mapped[list["CartItem"]] = relationship(cascade="all, delete-orphan", order_by="CartItem.dish_id")


class CartItem(Base):
    __tablename__ = "cart_items"
    __table_args__ = (CheckConstraint("quantity > 0", name="quantity_positive"),)

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("carts.user_id", ondelete="CASCADE"), primary_key=True)
    dish_id: Mapped[str] = mapped_column(ForeignKey("dishes.id"), primary_key=True)
    quantity: Mapped[int]

    dish: Mapped[Dish] = relationship()


class Confirmation(Base):
    """Permission to place one exact order: this user, this cart version, this total, this address.

    `step` is 1 for the confirmation a preview returns. Orders that need asking twice go through a
    second row with step 2, which exists only after step 1 has been used.
    """

    __tablename__ = "confirmations"
    __table_args__ = (CheckConstraint("step in (1, 2)", name="step_valid"),)

    id: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    cart_version: Mapped[int]
    total_paise: Mapped[int]
    address: Mapped[str]
    limits: Mapped[dict[str, Any]]
    step: Mapped[int]
    next_id: Mapped[str | None] = mapped_column(ForeignKey("confirmations.id"))
    used_at: Mapped[datetime | None]
    expires_at: Mapped[datetime]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


# --- orders ---------------------------------------------------------------------------------


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (Index("ix_orders_user_placed", "user_id", "placed_at"),)

    id: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    restaurant_id: Mapped[str] = mapped_column(ForeignKey("restaurants.id"))
    # Unique: even a bug in the application code cannot turn one confirmation into two orders.
    confirmation_id: Mapped[str] = mapped_column(ForeignKey("confirmations.id"), unique=True)
    total_paise: Mapped[int]
    eta_minutes: Mapped[int]
    address: Mapped[str]
    placed_at: Mapped[datetime]

    restaurant: Mapped[Restaurant] = relationship()
    items: Mapped[list["OrderItem"]] = relationship(cascade="all, delete-orphan", order_by="OrderItem.dish_id")
    events: Mapped[list["OrderEvent"]] = relationship(cascade="all, delete-orphan", order_by="OrderEvent.at")


class OrderItem(Base):
    """Name and price are copied, so an order never changes when the menu does."""

    __tablename__ = "order_items"

    order_id: Mapped[str] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), primary_key=True)
    dish_id: Mapped[str] = mapped_column(ForeignKey("dishes.id"), primary_key=True)
    name: Mapped[str]
    unit_price_paise: Mapped[int]
    quantity: Mapped[int]


class OrderEvent(Base):
    """The whole delivery timeline is written when the order is placed; `at` may be in the future.

    The current status is the latest event whose time has passed, so the simulator needs no
    background worker and survives restarts.
    """

    __tablename__ = "order_events"

    order_id: Mapped[str] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), primary_key=True)
    status: Mapped[str] = mapped_column(primary_key=True)
    at: Mapped[datetime]


# --- Genie ----------------------------------------------------------------------------------


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    state: Mapped[dict[str, Any]] = mapped_column(default=dict)
    messages: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list)
    updated_at: Mapped[datetime] = mapped_column(default=utcnow, onupdate=utcnow)
    # Set while a turn is being answered. It expires by itself, so a crashed turn cannot lock the chat.
    answering_until: Mapped[datetime | None]
