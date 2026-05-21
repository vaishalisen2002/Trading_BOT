#!/usr/bin/env python3
"""
CLI entry point for the Binance Futures Testnet trading bot.

Usage examples:
    # Market order
    python cli.py order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

    # Limit order
    python cli.py order --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 90000

    # Stop-Market order (bonus)
    python cli.py order --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 85000

    # Check account balance
    python cli.py balance

    # Ping the testnet
    python cli.py ping
"""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal

from bot.client import BinanceAPIError, BinanceFuturesClient
from bot.logging_config import get_logger, setup_logging
from bot.orders import place_order
from bot.validators import validate_all

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Output formatting
# ---------------------------------------------------------------------------

DIVIDER = "─" * 60


def _print_divider() -> None:
    print(DIVIDER)


def _print_order_request(params: dict) -> None:
    """Print a human-readable summary of the order about to be placed."""
    _print_divider()
    print("  ORDER REQUEST SUMMARY")
    _print_divider()
    print(f"  Symbol     : {params['symbol']}")
    print(f"  Side       : {params['side']}")
    print(f"  Type       : {params['order_type']}")
    print(f"  Quantity   : {params['quantity']}")
    if params.get("price"):
        print(f"  Price      : {params['price']}")
    if params.get("stop_price"):
        print(f"  Stop Price : {params['stop_price']}")
    _print_divider()


def _print_order_result(result: dict) -> None:
    """Print order response details."""
    if result["success"]:
        _print_divider()
        print("  ✅  ORDER PLACED SUCCESSFULLY")
        _print_divider()
        print(f"  Order ID      : {result['order_id']}")
        print(f"  Symbol        : {result['symbol']}")
        print(f"  Side          : {result['side']}")
        print(f"  Type          : {result['type']}")
        print(f"  Status        : {result['status']}")
        print(f"  Orig Qty      : {result['orig_qty']}")
        print(f"  Executed Qty  : {result['executed_qty']}")
        if result.get("avg_price") and result["avg_price"] != "0":
            print(f"  Avg Price     : {result['avg_price']}")
        if result.get("price") and result["price"] != "0":
            print(f"  Limit Price   : {result['price']}")
        if result.get("stop_price") and result["stop_price"] != "0":
            print(f"  Stop Price    : {result['stop_price']}")
        if result.get("time_in_force"):
            print(f"  Time In Force : {result['time_in_force']}")
        _print_divider()
    else:
        _print_divider()
        print("  ❌  ORDER FAILED")
        _print_divider()
        print(f"  Error: {result['error']}")
        _print_divider()


def _print_balance(balances: list[dict]) -> None:
    """Print account balance information."""
    _print_divider()
    print("  ACCOUNT BALANCES (non-zero)")
    _print_divider()
    non_zero = [b for b in balances if float(b.get("balance", 0)) != 0]
    if not non_zero:
        print("  No assets with non-zero balance.")
    for b in non_zero:
        print(
            f"  {b.get('asset', '?'):<8} "
            f"Balance: {float(b.get('balance', 0)):>16.6f}  "
            f"Available: {float(b.get('availableBalance', 0)):>16.6f}"
        )
    _print_divider()


# ---------------------------------------------------------------------------
# Sub-command handlers
# ---------------------------------------------------------------------------

def cmd_order(args: argparse.Namespace) -> int:
    """Handle the 'order' sub-command."""
    # --- Validate inputs ---
    try:
        params = validate_all(
            symbol=args.symbol,
            side=args.side,
            order_type=args.type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValueError as exc:
        print(f"\n  ⚠️  Validation error: {exc}\n")
        logger.warning("Input validation failed: %s", exc)
        return 1

    _print_order_request(params)

    # --- Confirm if requested ---
    if args.confirm:
        answer = input("  Proceed? [y/N] ").strip().lower()
        if answer not in ("y", "yes"):
            print("  Order cancelled by user.")
            return 0

    # --- Initialise client ---
    try:
        client = BinanceFuturesClient()
    except ValueError as exc:
        print(f"\n  ❌  Configuration error: {exc}\n")
        logger.error("Client init failed: %s", exc)
        return 1

    # --- Place order ---
    result = place_order(
        client=client,
        symbol=params["symbol"],
        side=params["side"],
        order_type=params["order_type"],
        quantity=params["quantity"],
        price=params.get("price"),
        stop_price=params.get("stop_price"),
        time_in_force=args.time_in_force or "GTC",
    )

    _print_order_result(result)

    if args.json:
        print("\n  Raw JSON response:")
        print(json.dumps(result["raw"], indent=2))

    return 0 if result["success"] else 1


def cmd_balance(args: argparse.Namespace) -> int:
    """Handle the 'balance' sub-command."""
    try:
        client = BinanceFuturesClient()
        balances = client.get_account_balance()
        _print_balance(balances)
        return 0
    except BinanceAPIError as exc:
        print(f"\n  ❌  API error {exc.code}: {exc.message}\n")
        logger.error("balance command failed: %s", exc)
        return 1
    except Exception as exc:
        print(f"\n  ❌  Unexpected error: {exc}\n")
        logger.exception("balance command failed: %s", exc)
        return 1


def cmd_ping(args: argparse.Namespace) -> int:
    """Handle the 'ping' sub-command."""
    try:
        client = BinanceFuturesClient()
        client.ping()
        server_time = client.get_server_time()
        _print_divider()
        print(f"  ✅  Testnet reachable | server_time={server_time}")
        _print_divider()
        return 0
    except Exception as exc:
        print(f"\n  ❌  Ping failed: {exc}\n")
        logger.error("ping command failed: %s", exc)
        return 1


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading-bot",
        description="Binance Futures Testnet trading bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python cli.py ping
  python cli.py balance
  python cli.py order --symbol BTCUSDT --side BUY  --type MARKET     --quantity 0.001
  python cli.py order --symbol BTCUSDT --side SELL --type LIMIT       --quantity 0.001 --price 90000
  python cli.py order --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 85000
  python cli.py order --symbol ETHUSDT --side BUY  --type LIMIT       --quantity 0.01  --price 2000 --confirm
        """,
    )

    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Console log verbosity (default: INFO; file always captures DEBUG).",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    # --- ping ---
    sub.add_parser("ping", help="Test connectivity to the Binance Futures Testnet.")

    # --- balance ---
    sub.add_parser("balance", help="Show futures account balances.")

    # --- order ---
    order_parser = sub.add_parser("order", help="Place a futures order.")
    order_parser.add_argument(
        "--symbol", required=True,
        help="Trading pair, e.g. BTCUSDT.",
    )
    order_parser.add_argument(
        "--side", required=True, choices=["BUY", "SELL"],
        help="Order side.",
    )
    order_parser.add_argument(
        "--type", required=True,
        choices=["MARKET", "LIMIT", "STOP_MARKET"],
        dest="type",
        help="Order type.",
    )
    order_parser.add_argument(
        "--quantity", required=True, type=Decimal,
        help="Order quantity (base asset).",
    )
    order_parser.add_argument(
        "--price", type=Decimal, default=None,
        help="Limit price (required for LIMIT orders).",
    )
    order_parser.add_argument(
        "--stop-price", type=Decimal, default=None, dest="stop_price",
        help="Stop trigger price (required for STOP_MARKET orders).",
    )
    order_parser.add_argument(
        "--time-in-force", default="GTC",
        choices=["GTC", "IOC", "FOK"],
        dest="time_in_force",
        help="Time-in-force for LIMIT orders (default: GTC).",
    )
    order_parser.add_argument(
        "--confirm", action="store_true",
        help="Prompt for confirmation before placing the order.",
    )
    order_parser.add_argument(
        "--json", action="store_true",
        help="Also print the raw JSON response.",
    )

    return parser


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    setup_logging(log_level=args.log_level)
    logger.debug("CLI args: %s", vars(args))

    dispatch = {
        "ping": cmd_ping,
        "balance": cmd_balance,
        "order": cmd_order,
    }

    handler = dispatch.get(args.command)
    if handler is None:
        parser.print_help()
        sys.exit(1)

    sys.exit(handler(args))


if __name__ == "__main__":
    main()
