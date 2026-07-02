#!/usr/bin/env python3
"""
CLI entry point for the Simplified Trading Bot (Binance Futures Testnet).

Usage examples:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

    python cli.py --symbol BTCUSDT --side SELL --type LIMIT \\
        --quantity 0.01 --price 65000

    python cli.py --symbol BTCUSDT --side BUY --type STOP \\
        --quantity 0.01 --price 64000 --stop-price 64500

Credentials are read from environment variables (see README.md):
    BINANCE_TESTNET_API_KEY
    BINANCE_TESTNET_API_SECRET
"""

import argparse
import os
import sys

from bot.client import BinanceAPIError, BinanceNetworkError, FuturesTestnetClient
from bot.logging_config import setup_logging
from bot.orders import OrderRequest, format_response_for_display, place_order
from bot.validators import (
    ValidationError,
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

DEFAULT_BASE_URL = "https://testnet.binancefuture.com"


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Place MARKET / LIMIT / STOP orders on Binance Futures Testnet (USDT-M)."
    )
    parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, choices=["BUY", "SELL", "buy", "sell"])
    parser.add_argument(
        "--type", dest="order_type", required=True,
        choices=["MARKET", "LIMIT", "STOP", "market", "limit", "stop"],
    )
    parser.add_argument("--quantity", required=True, help="Order quantity, e.g. 0.01")
    parser.add_argument("--price", required=False, help="Required for LIMIT / STOP orders")
    parser.add_argument(
        "--stop-price", dest="stop_price", required=False,
        help="Required for STOP orders (the trigger price)",
    )
    parser.add_argument(
        "--base-url", default=DEFAULT_BASE_URL,
        help=f"Futures Testnet base URL (default: {DEFAULT_BASE_URL})",
    )
    parser.add_argument(
        "--log-level", default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Console log verbosity (file log always captures DEBUG).",
    )
    return parser


def load_credentials():
    api_key = os.environ.get("BINANCE_TESTNET_API_KEY")
    api_secret = os.environ.get("BINANCE_TESTNET_API_SECRET")
    if not api_key or not api_secret:
        print(
            "ERROR: Missing credentials. Set BINANCE_TESTNET_API_KEY and "
            "BINANCE_TESTNET_API_SECRET as environment variables (see README.md).",
            file=sys.stderr,
        )
        sys.exit(1)
    return api_key, api_secret


def main():
    parser = build_arg_parser()
    args = parser.parse_args()

    logger = setup_logging(log_level=args.log_level)

    # ---- validate input --------------------------------------------------------
    try:
        symbol = validate_symbol(args.symbol)
        side = validate_side(args.side)
        order_type = validate_order_type(args.order_type)
        quantity = validate_quantity(args.quantity)
        price = validate_price(args.price, order_type)
        stop_price = validate_stop_price(args.stop_price, order_type)
    except ValidationError as exc:
        logger.error("Input validation failed: %s", exc)
        print(f"\nINVALID INPUT: {exc}\n")
        sys.exit(1)

    request = OrderRequest(
        symbol=symbol, side=side, order_type=order_type,
        quantity=quantity, price=price, stop_price=stop_price,
    )

    print("\n=== Order Request Summary ===")
    print(f"  {request.summary()}")
    print("==============================\n")

    # ---- set up client & place order -------------------------------------------
    api_key, api_secret = load_credentials()
    client = FuturesTestnetClient(api_key=api_key, api_secret=api_secret, base_url=args.base_url)

    try:
        response = place_order(client, request)
    except BinanceAPIError as exc:
        print(f"\nFAILED: Binance rejected the order (status {exc.status_code}).")
        print(f"  Details: {exc.payload}\n")
        sys.exit(1)
    except BinanceNetworkError as exc:
        print(f"\nFAILED: Could not reach Binance Testnet ({exc}).")
        print("  Check your network connection and try again.\n")
        sys.exit(1)
    except Exception as exc:  # last-resort safety net; logged with full traceback
        logger.exception("Unexpected error while placing order")
        print(f"\nFAILED: Unexpected error: {exc}\n")
        sys.exit(1)

    print("=== Order Response ===")
    print(format_response_for_display(response))
    print("=======================")
    print("\nSUCCESS: Order placed.\n")


if __name__ == "__main__":
    main()
