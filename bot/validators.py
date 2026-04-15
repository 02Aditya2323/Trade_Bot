"""Input validation for CLI arguments."""
from __future__ import annotations

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}


class ValidationError(ValueError):
    """Raised when user input fails validation."""


def validate_symbol(symbol: str) -> str:
    s = symbol.strip().upper()
    if not s.isalnum():
        raise ValidationError(f"Symbol '{symbol}' is invalid. Use alphanumeric only, e.g. BTCUSDT.")
    if len(s) < 3:
        raise ValidationError(f"Symbol '{symbol}' seems too short.")
    return s


def validate_side(side: str) -> str:
    s = side.strip().upper()
    if s not in VALID_SIDES:
        raise ValidationError(f"Side '{side}' is invalid. Choose from: {', '.join(VALID_SIDES)}.")
    return s


def validate_order_type(order_type: str) -> str:
    t = order_type.strip().upper()
    if t not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Order type '{order_type}' is invalid. Choose from: {', '.join(VALID_ORDER_TYPES)}."
        )
    return t


def validate_quantity(quantity: str) -> float:
    try:
        q = float(quantity)
    except (TypeError, ValueError):
        raise ValidationError(f"Quantity '{quantity}' is not a valid number.")
    if q <= 0:
        raise ValidationError(f"Quantity must be greater than 0. Got: {q}")
    return q


def validate_price(price: str | None, order_type: str) -> float | None:
    if order_type == "LIMIT":
        if price is None:
            raise ValidationError("Price is required for LIMIT orders.")
        try:
            p = float(price)
        except (TypeError, ValueError):
            raise ValidationError(f"Price '{price}' is not a valid number.")
        if p <= 0:
            raise ValidationError(f"Price must be greater than 0. Got: {p}")
        return p
    if order_type == "STOP_MARKET":
        if price is None:
            raise ValidationError("Stop price (--price) is required for STOP_MARKET orders.")
        try:
            p = float(price)
        except (TypeError, ValueError):
            raise ValidationError(f"Stop price '{price}' is not a valid number.")
        if p <= 0:
            raise ValidationError(f"Stop price must be greater than 0. Got: {p}")
        return p
    return None  # MARKET — price not needed


def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: str | None,
) -> dict:
    """Run all validators and return a clean params dict."""
    return {
        "symbol": validate_symbol(symbol),
        "side": validate_side(side),
        "order_type": validate_order_type(order_type),
        "quantity": validate_quantity(quantity),
        "price": validate_price(price, order_type.strip().upper()),
    }
