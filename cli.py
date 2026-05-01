#!/usr/bin/env python3
"""
cli.py – Command-line entry point for the Binance Futures Testnet Trading Bot.

Usage examples
--------------
# Market buy
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Limit sell
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 100000

# Stop-market buy (bonus order type)
python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 95000

API credentials are read from environment variables:
  BINANCE_API_KEY
  BINANCE_API_SECRET
or from a .env file in the project root (loaded automatically if python-dotenv is installed).
"""

from __future__ import annotations

import argparse
import os
import sys
import textwrap

# ── Optional .env loading ──────────────────────────────────────────────────
try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass  # python-dotenv not installed – rely on real env vars

from bot.client import BinanceAPIError, BinanceFuturesClient
from bot.logging_config import get_logger
from bot.orders import (
    place_limit_order,
    place_market_order,
    place_stop_market_order,
)
from bot.validators import (
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

logger = get_logger()

# ── Pretty-print helpers ───────────────────────────────────────────────────

BANNER = "=" * 60
SUCCESS = "✅"
FAILURE = "❌"


def _print_request_summary(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float | None,
    stop_price: float | None,
) -> None:
    print(f"\n{BANNER}")
    print("  ORDER REQUEST SUMMARY")
    print(BANNER)
    print(f"  Symbol     : {symbol}")
    print(f"  Side       : {side}")
    print(f"  Type       : {order_type}")
    print(f"  Quantity   : {quantity}")
    if price is not None:
        print(f"  Price      : {price}")
    if stop_price is not None:
        print(f"  Stop Price : {stop_price}")
    print(BANNER)


def _print_result(result) -> None:
    print(f"\n{BANNER}")
    print("  ORDER RESPONSE")
    print(BANNER)
    for line in result.summary_lines():
        print(line)
    print(BANNER)
    if result.is_filled():
        print(f"\n{SUCCESS}  Order FILLED successfully!\n")
    else:
        print(
            f"\n{SUCCESS}  Order accepted by exchange "
            f"(status: {result.status}).\n"
        )


# ── Argument parser ────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=textwrap.dedent(
            """\
            Binance Futures Testnet – CLI Trading Bot
            -----------------------------------------
            Places MARKET, LIMIT, or STOP_MARKET orders on the USDT-M testnet.

            Credentials must be set as environment variables (or in a .env file):
              BINANCE_API_KEY
              BINANCE_API_SECRET
            """
        ),
        epilog=textwrap.dedent(
            """\
            Examples:
              python cli.py --symbol BTCUSDT --side BUY  --type MARKET     --quantity 0.001
              python cli.py --symbol BTCUSDT --side SELL --type LIMIT       --quantity 0.001 --price 100000
              python cli.py --symbol BTCUSDT --side BUY  --type STOP_MARKET --quantity 0.001 --stop-price 95000
            """
        ),
    )

    parser.add_argument(
        "--symbol", required=True, help="Trading pair, e.g. BTCUSDT"
    )
    parser.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL", "buy", "sell"],
        help="Order side: BUY or SELL",
    )
    parser.add_argument(
        "--type",
        dest="order_type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_MARKET", "market", "limit", "stop_market"],
        help="Order type: MARKET, LIMIT, or STOP_MARKET",
    )
    parser.add_argument(
        "--quantity",
        required=True,
        type=float,
        help="Order quantity (e.g. 0.001 for BTC)",
    )
    parser.add_argument(
        "--price",
        type=float,
        default=None,
        help="Limit price (required for LIMIT orders)",
    )
    parser.add_argument(
        "--stop-price",
        type=float,
        default=None,
        dest="stop_price",
        help="Stop trigger price (required for STOP_MARKET orders)",
    )
    parser.add_argument(
        "--tif",
        default="GTC",
        choices=["GTC", "IOC", "FOK", "GTX"],
        help="Time-in-force for LIMIT orders (default: GTC)",
    )
    return parser


# ── Main ───────────────────────────────────────────────────────────────────

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    # ── 1. Load credentials ────────────────────────────────────────────────
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()

    if not api_key or not api_secret:
        logger.error(
            "BINANCE_API_KEY and BINANCE_API_SECRET environment variables are not set."
        )
        print(
            f"\n{FAILURE}  Missing credentials.\n"
            "  Set BINANCE_API_KEY and BINANCE_API_SECRET as environment variables\n"
            "  or add them to a .env file in the project root.\n"
        )
        sys.exit(1)

    # ── 2. Validate inputs ─────────────────────────────────────────────────
    try:
        symbol = validate_symbol(args.symbol)
        side = validate_side(args.side)
        order_type = validate_order_type(args.order_type)
        quantity = validate_quantity(args.quantity)
        price = validate_price(args.price, order_type)
        stop_price = validate_stop_price(args.stop_price, order_type)
    except ValueError as exc:
        logger.error("Input validation failed: %s", exc)
        print(f"\n{FAILURE}  Validation error: {exc}\n")
        sys.exit(1)

    # ── 3. Print request summary ───────────────────────────────────────────
    _print_request_summary(symbol, side, order_type, quantity, price, stop_price)

    # ── 4. Build client & dispatch ─────────────────────────────────────────
    try:
        client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret)

        if order_type == "MARKET":
            result = place_market_order(client, symbol, side, quantity)

        elif order_type == "LIMIT":
            result = place_limit_order(
                client, symbol, side, quantity, price, time_in_force=args.tif
            )

        elif order_type == "STOP_MARKET":
            result = place_stop_market_order(
                client, symbol, side, quantity, stop_price
            )

        else:
            raise ValueError(f"Unhandled order type: {order_type}")

    except BinanceAPIError as exc:
        logger.error("Binance API error: code=%s msg=%s", exc.code, exc.msg)
        print(f"\n{FAILURE}  Binance API error [{exc.code}]: {exc.msg}\n")
        sys.exit(1)

    except (ConnectionError, TimeoutError) as exc:
        logger.error("Network error: %s", exc)
        print(f"\n{FAILURE}  Network error: {exc}\n")
        sys.exit(1)

    except Exception as exc:  # noqa: BLE001
        logger.exception("Unexpected error: %s", exc)
        print(f"\n{FAILURE}  Unexpected error: {exc}\n")
        sys.exit(1)

    # ── 5. Print result ────────────────────────────────────────────────────
    _print_result(result)


if __name__ == "__main__":
    main()
