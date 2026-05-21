"""
Order placement logic for Binance Futures Testnet.

This module sits between the CLI layer and the raw API client.
It builds order payloads, submits them, and returns structured result dicts.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Optional

from bot.client import BinanceAPIError, BinanceFuturesClient
from bot.logging_config import get_logger

logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Result helpers
# ---------------------------------------------------------------------------

def _ok(raw: dict) -> dict:
    """Wrap a successful Binance response in a normalised result dict."""
    return {
        "success": True,
        "order_id": raw.get("orderId"),
        "symbol": raw.get("symbol"),
        "side": raw.get("side"),
        "type": raw.get("type"),
        "status": raw.get("status"),
        "orig_qty": raw.get("origQty"),
        "executed_qty": raw.get("executedQty"),
        "avg_price": raw.get("avgPrice") or raw.get("price"),
        "price": raw.get("price"),
        "stop_price": raw.get("stopPrice"),
        "time_in_force": raw.get("timeInForce"),
        "client_order_id": raw.get("clientOrderId"),
        "update_time": raw.get("updateTime"),
        "raw": raw,
    }


def _fail(message: str, raw: dict | None = None) -> dict:
    """Wrap a failure in a normalised result dict."""
    return {
        "success": False,
        "error": message,
        "raw": raw or {},
    }


# ---------------------------------------------------------------------------
# Order builders
# ---------------------------------------------------------------------------

def _build_market_order(symbol: str, side: str, quantity: Decimal) -> dict:
    return {
        "symbol": symbol,
        "side": side,
        "type": "MARKET",
        "quantity": str(quantity),
    }


def _build_limit_order(
    symbol: str,
    side: str,
    quantity: Decimal,
    price: Decimal,
    time_in_force: str = "GTC",
) -> dict:
    return {
        "symbol": symbol,
        "side": side,
        "type": "LIMIT",
        "quantity": str(quantity),
        "price": str(price),
        "timeInForce": time_in_force,
    }


def _build_stop_market_order(
    symbol: str,
    side: str,
    quantity: Decimal,
    stop_price: Decimal,
) -> dict:
    return {
        "symbol": symbol,
        "side": side,
        "type": "STOP_MARKET",
        "quantity": str(quantity),
        "stopPrice": str(stop_price),
    }


# ---------------------------------------------------------------------------
# Public order functions
# ---------------------------------------------------------------------------

def place_market_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: Decimal,
) -> dict:
    """
    Place a MARKET order.

    Args:
        client: Authenticated Binance client.
        symbol: Trading pair, e.g. 'BTCUSDT'.
        side: 'BUY' or 'SELL'.
        quantity: Order quantity.

    Returns:
        Normalised result dict with success/failure info.
    """
    params = _build_market_order(symbol, side, quantity)

    logger.info(
        "Placing MARKET order | symbol=%s side=%s qty=%s",
        symbol, side, quantity,
    )
    logger.debug("Order params: %s", params)

    try:
        raw = client.place_order(params)
        logger.info(
            "MARKET order placed | orderId=%s status=%s executedQty=%s avgPrice=%s",
            raw.get("orderId"),
            raw.get("status"),
            raw.get("executedQty"),
            raw.get("avgPrice"),
        )
        return _ok(raw)

    except BinanceAPIError as exc:
        logger.error("MARKET order failed | code=%d msg=%s", exc.code, exc.message)
        return _fail(str(exc))

    except Exception as exc:
        logger.exception("Unexpected error placing MARKET order: %s", exc)
        return _fail(f"Unexpected error: {exc}")


def place_limit_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: Decimal,
    price: Decimal,
    time_in_force: str = "GTC",
) -> dict:
    """
    Place a LIMIT order.

    Args:
        client: Authenticated Binance client.
        symbol: Trading pair.
        side: 'BUY' or 'SELL'.
        quantity: Order quantity.
        price: Limit price.
        time_in_force: GTC (default), IOC, or FOK.

    Returns:
        Normalised result dict.
    """
    params = _build_limit_order(symbol, side, quantity, price, time_in_force)

    logger.info(
        "Placing LIMIT order | symbol=%s side=%s qty=%s price=%s tif=%s",
        symbol, side, quantity, price, time_in_force,
    )
    logger.debug("Order params: %s", params)

    try:
        raw = client.place_order(params)
        logger.info(
            "LIMIT order placed | orderId=%s status=%s executedQty=%s price=%s",
            raw.get("orderId"),
            raw.get("status"),
            raw.get("executedQty"),
            raw.get("price"),
        )
        return _ok(raw)

    except BinanceAPIError as exc:
        logger.error("LIMIT order failed | code=%d msg=%s", exc.code, exc.message)
        return _fail(str(exc))

    except Exception as exc:
        logger.exception("Unexpected error placing LIMIT order: %s", exc)
        return _fail(f"Unexpected error: {exc}")


def place_stop_market_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: Decimal,
    stop_price: Decimal,
) -> dict:
    """
    Place a STOP_MARKET order (bonus order type).

    Args:
        client: Authenticated Binance client.
        symbol: Trading pair.
        side: 'BUY' or 'SELL'.
        quantity: Order quantity.
        stop_price: Trigger price for the stop.

    Returns:
        Normalised result dict.
    """
    params = _build_stop_market_order(symbol, side, quantity, stop_price)

    logger.info(
        "Placing STOP_MARKET order | symbol=%s side=%s qty=%s stopPrice=%s",
        symbol, side, quantity, stop_price,
    )
    logger.debug("Order params: %s", params)

    try:
        raw = client.place_order(params)
        logger.info(
            "STOP_MARKET order placed | orderId=%s status=%s stopPrice=%s",
            raw.get("orderId"),
            raw.get("status"),
            raw.get("stopPrice"),
        )
        return _ok(raw)

    except BinanceAPIError as exc:
        logger.error("STOP_MARKET order failed | code=%d msg=%s", exc.code, exc.message)
        return _fail(str(exc))

    except Exception as exc:
        logger.exception("Unexpected error placing STOP_MARKET order: %s", exc)
        return _fail(f"Unexpected error: {exc}")


# ---------------------------------------------------------------------------
# Dispatcher
# ---------------------------------------------------------------------------

def place_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: Decimal,
    price: Optional[Decimal] = None,
    stop_price: Optional[Decimal] = None,
    time_in_force: str = "GTC",
) -> dict:
    """
    Dispatch to the correct order function based on order_type.

    Args:
        client: Authenticated Binance client.
        symbol: Trading pair.
        side: 'BUY' or 'SELL'.
        order_type: 'MARKET', 'LIMIT', or 'STOP_MARKET'.
        quantity: Order quantity.
        price: Limit price (required for LIMIT).
        stop_price: Stop trigger price (required for STOP_MARKET).
        time_in_force: GTC / IOC / FOK (LIMIT only).

    Returns:
        Normalised result dict.

    Raises:
        ValueError: If required parameters are missing for the given order type.
    """
    if order_type == "MARKET":
        return place_market_order(client, symbol, side, quantity)

    elif order_type == "LIMIT":
        if price is None:
            raise ValueError("price is required for LIMIT orders.")
        return place_limit_order(client, symbol, side, quantity, price, time_in_force)

    elif order_type == "STOP_MARKET":
        if stop_price is None:
            raise ValueError("stop_price is required for STOP_MARKET orders.")
        return place_stop_market_order(client, symbol, side, quantity, stop_price)

    else:
        raise ValueError(f"Unsupported order type: {order_type}")
