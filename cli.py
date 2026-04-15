#!/usr/bin/env python3
"""cli.py — thin argparse shell that delegates UI to bot/tui.py."""
from __future__ import annotations

import argparse
import sys

from bot.client import BinanceClient, BinanceAPIError
from bot.logging_config import setup_logging
from bot.orders import place_order
from bot import tui

logger = setup_logging()


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet trading bot (TUI)",
    )
    # All args are optional — omitting any triggers the interactive TUI prompt
    p.add_argument("--symbol",    default=None)
    p.add_argument("--side",      default=None)
    p.add_argument("--type",      dest="order_type", default=None)
    p.add_argument("--quantity",  default=None)
    p.add_argument("--price",     default=None)
    p.add_argument("--log-level", default="INFO",
                   choices=["DEBUG", "INFO", "WARNING", "ERROR"])
    return p


def main() -> None:
    args = _build_parser().parse_args()
    setup_logging(args.log_level)

    # ── 1. Collect + validate params (TUI handles all prompts & errors) ──
    params = tui.collect_order_params(
        args_symbol     = args.symbol,
        args_side       = args.side,
        args_order_type = args.order_type,
        args_quantity   = args.quantity,
        args_price      = args.price,
    )

    # ── 2. Confirm ────────────────────────────────────────────────────
    if not tui.confirm_order(params):
        logger.info("Order cancelled by user.")
        print("  Cancelled.")
        sys.exit(0)

    # ── 3. Credentials ────────────────────────────────────────────────
    api_key, api_secret = tui._get_credentials()

    try:
        client = BinanceClient(api_key=api_key, api_secret=api_secret)
    except ValueError as exc:
        tui.show_error(str(exc))
        sys.exit(1)

    # ── 4. Connectivity check ─────────────────────────────────────────
    try:
        client.get_server_time()
    except Exception as exc:
        tui.show_connection_error(exc)
        sys.exit(1)

    # ── 5. Place order ────────────────────────────────────────────────
    try:
        response = place_order(
            client     = client,
            symbol     = params["symbol"],
            side       = params["side"],
            order_type = params["order_type"],
            quantity   = params["quantity"],
            price      = params["price"],
        )
        tui.show_order_result(response)

    except BinanceAPIError as exc:
        tui.show_error(exc.message, code=exc.code)
        sys.exit(1)
    except Exception as exc:
        logger.exception("Unexpected error: %s", exc)
        tui.show_error(str(exc))
        sys.exit(1)


if __name__ == "__main__":
    main()