"""Which dishes suit which time of day. Pure functions, shared by the home screen and the agent."""

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

INDIA = ZoneInfo("Asia/Kolkata")

# Our own choice of what suits which meal, by dish name without the size. The dataset does not say.
SUITS: dict[str, set[str]] = {
    "breakfast": {"Idli Sambar", "Medu Vada", "Rava Upma", "Masala Dosa", "Mysore Masala Dosa", "Aloo Paratha"},
    "lunch": {"Veg Thali", "Lemon Rice", "Jeera Rice", "Veg Dum Biryani", "Hyderabadi Chicken Biryani", "Chole Bhature",
              "Grilled Chicken Bowl", "Quinoa Salad", "Millet Khichdi", "Egg Fried Rice", "Fish Fry"},
    "snacks": {"Pani Puri", "Bhel Puri", "Pav Bhaji", "Vada Pav", "Dabeli", "Sprouts Chaat", "Chicken Kathi Roll",
               "Medu Vada"},
    "dinner": {"Butter Chicken", "Dal Makhani", "Paneer Butter Masala", "Kadai Paneer", "Rogan Josh", "Mutton Biryani",
               "Paneer Biryani", "Prawn Curry", "Veg Hakka Noodles", "Kung Pao Chicken", "Chettinad Chicken"},
    "late night": {"Chicken Kathi Roll", "Schezwan Fried Rice", "Veg Hakka Noodles", "Chilli Paneer", "Egg Biryani",
                   "Chocolate Brownie", "Gulab Jamun"},
}  # fmt: skip


def india_now() -> datetime:
    return datetime.now(UTC).astimezone(INDIA)


def meal_at(now: datetime) -> str:
    hour = now.astimezone(INDIA).hour
    starts = ((5, "breakfast"), (11, "lunch"), (16, "snacks"), (19, "dinner"), (23, "late night"))
    return next((meal for start, meal in reversed(starts) if hour >= start), "late night")
