"""
Input validation for trading bot CLI parameters.
All validation functions raise ValueError with clear messages on failure.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Optional

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}

# Sanity-check bounds (not exchange limits — just obvious typo guards)
MIN_QUANTITY = Decimal("0.000001")
MAX_QUANTITY = Decimal("1_000_000")
MIN_PRICE = Decimal("0.000001")
MAX_PRICE = Decimal("10_000_000")


def validate_symbol(symbol: str) -> str:
    """
    Normalise and validate a trading symbol.

    Args:
        symbol: Raw symbol string, e.g. 'btcusdt' or 'BTCUSDT'.

    Returns:
        Upper-cased symbol.

    Raises:
        ValueError: If the symbol is empty or contains invalid characters.
    """
    if not symbol or not symbol.strip():
        raise ValueError("Symbol must not be empty.")
    cleaned = symbol.strip().upper()
    if not cleaned.isalpha():
        raise ValueError(
            f"Symbol '{cleaned}' contains invalid characters. "
            "Use letters only, e.g. BTCUSDT."
        )
    if len(cleaned) < 5 or len(cleaned) > 12:
        raise ValueError(
            f"Symbol '{cleaned}' looks wrong (length {len(cleaned)}). "
            "Expected something like BTCUSDT or ETHUSDT."
        )
    return cleaned


def validate_side(side: str) -> str:
    """
    Validate order side.

    Args:
        side: 'BUY' or 'SELL' (case-insensitive).

    Returns:
        Upper-cased side string.

    Raises:
        ValueError: If side is not BUY or SELL.
    """
    normalised = side.strip().upper()
    if normalised not in VALID_SIDES:
        raise ValueError(
            f"Invalid side '{side}'. Must be one of: {', '.join(sorted(VALID_SIDES))}."
        )
    return normalised


def validate_order_type(order_type: str) -> str:
    """
    Validate order type.

    Args:
        order_type: 'MARKET', 'LIMIT', or 'STOP_MARKET' (case-insensitive).

    Returns:
        Upper-cased order type.

    Raises:
        ValueError: If order type is unsupported.
    """
    normalised = order_type.strip().upper()
    if normalised not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{order_type}'. "
            f"Must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return normalised


def validate_quantity(quantity: str | float | Decimal) -> Decimal:
    """
    Parse and validate order quantity.

    Args:
        quantity: Quantity as string, float, or Decimal.

    Returns:
        Validated Decimal quantity.

    Raises:
        ValueError: If quantity is non-numeric, zero, or out of bounds.
    """
    try:
        qty = Decimal(str(quantity))
    except InvalidOperation:
        raise ValueError(f"Quantity '{quantity}' is not a valid number.")
    if qty <= 0:
        raise ValueError(f"Quantity must be greater than zero. Got: {qty}.")
    if qty < MIN_QUANTITY:
        raise ValueError(f"Quantity {qty} is below minimum allowed ({MIN_QUANTITY}).")
    if qty > MAX_QUANTITY:
        raise ValueError(f"Quantity {qty} exceeds maximum allowed ({MAX_QUANTITY}).")
    return qty


def validate_price(
    price: str | float | Decimal | None,
    order_type: str,
) -> Optional[Decimal]:
    """
    Parse and validate order price.

    Price is required for LIMIT and STOP_MARKET orders, forbidden for MARKET.

    Args:
        price: Price as string, float, Decimal, or None.
        order_type: The order type (used to determine whether price is required).

    Returns:
        Validated Decimal price, or None for MARKET orders.

    Raises:
        ValueError: If price requirements are not met.
    """
    normalised_type = order_type.strip().upper()

    if normalised_type in ("MARKET", "STOP_MARKET"):
        if price is not None and str(price).strip() not in ("", "0", "0.0"):
            raise ValueError(
                f"Price must not be specified for {normalised_type} orders."
            )
        return None

    # LIMIT requires a price
    if price is None or str(price).strip() == "":
        raise ValueError(
            f"Price is required for {normalised_type} orders."
        )

    try:
        p = Decimal(str(price))
    except InvalidOperation:
        raise ValueError(f"Price '{price}' is not a valid number.")

    if p <= 0:
        raise ValueError(f"Price must be greater than zero. Got: {p}.")
    if p < MIN_PRICE:
        raise ValueError(f"Price {p} is below minimum allowed ({MIN_PRICE}).")
    if p > MAX_PRICE:
        raise ValueError(f"Price {p} exceeds maximum allowed ({MAX_PRICE}).")

    return p


def validate_stop_price(
    stop_price: str | float | Decimal | None,
    order_type: str,
) -> Optional[Decimal]:
    """
    Parse and validate stop price (only used for STOP_MARKET orders).

    Args:
        stop_price: Stop price value or None.
        order_type: The order type.

    Returns:
        Validated Decimal stop price, or None.

    Raises:
        ValueError: If stop price is required but missing/invalid.
    """
    normalised_type = order_type.strip().upper()

    if normalised_type != "STOP_MARKET":
        return None

    if stop_price is None or str(stop_price).strip() == "":
        raise ValueError("Stop price (--stop-price) is required for STOP_MARKET orders.")

    try:
        sp = Decimal(str(stop_price))
    except InvalidOperation:
        raise ValueError(f"Stop price '{stop_price}' is not a valid number.")

    if sp <= 0:
        raise ValueError(f"Stop price must be greater than zero. Got: {sp}.")

    return sp


def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float | Decimal,
    price: str | float | Decimal | None = None,
    stop_price: str | float | Decimal | None = None,
) -> dict:
    """
    Run all validators and return a clean parameter dict.

    Returns:
        Dictionary with validated and normalised values.

    Raises:
        ValueError: On the first validation failure encountered.
    """
    validated_type = validate_order_type(order_type)
    return {
        "symbol": validate_symbol(symbol),
        "side": validate_side(side),
        "order_type": validated_type,
        "quantity": validate_quantity(quantity),
        "price": validate_price(price, validated_type),
        "stop_price": validate_stop_price(stop_price, validated_type),
    }
