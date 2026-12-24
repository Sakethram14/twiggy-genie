"""What Genie remembers about one conversation. Saved as JSON in the conversations table."""

from typing import Any

from pydantic import BaseModel, Field

from app.agent.understand import Understanding


class Option(BaseModel):
    """A dish Genie has shown, kept so "the second one" and "something cheaper" can be resolved."""

    dish_id: str
    name: str
    restaurant_id: str
    restaurant: str
    price: float
    rating: float
    spice_level: int
    eta_minutes: int
    veg_type: str
    allergens: list[str]


class PendingOrder(BaseModel):
    """A preview the user has seen and may now say yes to."""

    confirmation_id: str
    step: int  # 2 when this is the second time we ask
    total: float


class Offer(BaseModel):
    """A cart change Genie proposed. A yes accepts it. It is never an order."""

    dish_id: str
    quantity: int
    mode: str = "add"


class AgentState(BaseModel):
    # Limits stated in this conversation. They stay in force until changed or an order is placed.
    max_total: float | None = None
    max_eta_minutes: int | None = None
    diet: str | None = None
    avoid_allergens: list[str] = Field(default_factory=list)
    min_spice: int | None = None
    max_spice: int | None = None
    # What we are looking for
    query: str = ""
    cuisine: str | None = None
    quantity: int = 1
    ordering: bool = False  # the user asked to order, not just to browse
    # What is on the table
    shown: list[Option] = Field(default_factory=list)
    offer: Offer | None = None
    pending: PendingOrder | None = None
    last_order_id: str | None = None

    def remember_limits(self, said: Understanding) -> None:
        """Newer limits replace older ones. Allergens only accumulate: dropping one must be deliberate."""
        if said.clears_limits:
            self.max_total = self.max_eta_minutes = self.min_spice = self.max_spice = None
        self.max_total = said.max_total or self.max_total
        self.max_eta_minutes = said.max_eta_minutes or self.max_eta_minutes
        self.diet = said.diet or self.diet
        self.avoid_allergens = sorted({*self.avoid_allergens, *said.avoid_allergens})
        if said.min_spice is not None or said.max_spice is not None:
            self.min_spice, self.max_spice = said.min_spice, said.max_spice

    def limits(self) -> dict[str, Any]:
        """The limits in the form preview_order takes."""
        every = {
            "max_total": self.max_total,
            "max_eta_minutes": self.max_eta_minutes,
            "diet": self.diet,
            "avoid_allergens": self.avoid_allergens,
        }
        return {name: value for name, value in every.items() if value}

    def finish_order(self, order_id: str) -> None:
        """An order is done: start clean, remember only which order it was."""
        clean = AgentState(last_order_id=order_id)
        for name in AgentState.model_fields:
            setattr(self, name, getattr(clean, name))
