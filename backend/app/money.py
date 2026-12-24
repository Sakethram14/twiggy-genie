"""Money is stored and compared as integer paise. Rupees appear only at the edges."""

from decimal import Decimal, InvalidOperation

from app.errors import DomainError


def to_paise(rupees: int | float | str | Decimal) -> int:
    """Convert exactly. Going through str() avoids binary-float surprises such as 299.99 -> 29998."""
    try:
        paise = Decimal(str(rupees)) * 100
    except InvalidOperation as exc:
        raise DomainError("INVALID_AMOUNT", "That is not a valid rupee amount.", 422) from exc
    if not paise.is_finite() or paise != paise.to_integral_value():
        raise DomainError("INVALID_AMOUNT", "Rupee amounts can have at most two decimals.", 422)
    return int(paise)


def to_rupees(paise: int) -> int | float:
    """Whole rupees stay integers, like the dataset; anything else keeps its two decimals."""
    return paise // 100 if paise % 100 == 0 else paise / 100


def rupees(amount: int | float) -> str:
    """How amounts are written for people: ₹3,410 or ₹299.50."""
    return f"₹{amount:,.0f}" if float(amount).is_integer() else f"₹{amount:,.2f}"
