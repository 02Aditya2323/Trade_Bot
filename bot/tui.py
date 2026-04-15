"""bot/tui.py — Terminal UI layer using the 'rich' library."""
from __future__ import annotations

import os
import sys

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.table import Table
from rich.text import Text
from rich import box

from .validators import validate_all, ValidationError
from .logging_config import setup_logging

console = Console()
logger = setup_logging()

ORDER_TYPES = ["MARKET", "LIMIT", "STOP_MARKET"]
SIDES       = ["BUY", "SELL"]


def _header() -> None:
    console.print(Panel(
        Text("Binance Futures Testnet · Trading Bot", justify="center", style="bold"),
        subtitle="USDT-M Perpetuals",
        border_style="bright_black",
        padding=(0, 2),
    ))
    console.print()


def _pick(prompt: str, choices: list[str], default: str | None = None) -> str:
    """Show a numbered menu and return the chosen value."""
    for i, c in enumerate(choices, 1):
        console.print(f"  [dim]{i}.[/dim] {c}")
    while True:
        raw = Prompt.ask(prompt, default=str(choices.index(default) + 1) if default else None)
        if raw.isdigit() and 1 <= int(raw) <= len(choices):
            return choices[int(raw) - 1]
        up = raw.strip().upper()
        if up in choices:
            return up
        console.print(f"  [red]Please enter a number 1–{len(choices)} or the value directly.[/red]")


def _get_credentials() -> tuple[str, str]:
    api_key    = os.environ.get("BINANCE_API_KEY", "").strip()
    api_secret = os.environ.get("BINANCE_API_SECRET", "").strip()
    if not api_key:
        api_key    = Prompt.ask("[bold]API Key   [/bold]", password=True)
    if not api_secret:
        api_secret = Prompt.ask("[bold]API Secret[/bold]", password=True)
    return api_key, api_secret


def _show_summary(params: dict) -> None:
    t = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    t.add_column(style="dim", width=12)
    t.add_column(style="bold")

    t.add_row("Symbol",   params["symbol"])
    t.add_row("Side",
              f"[green]{params['side']}[/green]" if params["side"] == "BUY"
              else f"[red]{params['side']}[/red]")
    t.add_row("Type",     params["order_type"])
    t.add_row("Quantity", str(params["quantity"]))
    if params.get("price") is not None:
        label = "Stop Price" if params["order_type"] == "STOP_MARKET" else "Price"
        t.add_row(label, str(params["price"]))

    console.print(Panel(t, title="Order summary", border_style="bright_black"))


def _show_response(response: dict) -> None:
    t = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    t.add_column(style="dim", width=14)
    t.add_column(style="bold")

    status = response.get("status", "N/A")
    status_styled = (f"[green]{status}[/green]" if status == "FILLED"
                     else f"[yellow]{status}[/yellow]")

    t.add_row("Order ID",   str(response.get("orderId",       "N/A")))
    t.add_row("Status",     status_styled)
    t.add_row("Exec Qty",   str(response.get("executedQty",   "N/A")))
    t.add_row("Avg Price",  str(response.get("avgPrice",      "N/A")))
    t.add_row("Client OID", str(response.get("clientOrderId", "N/A")))

    console.print(Panel(t, title="Order response", border_style="green"))
    console.print()
    console.print("  [bold green]✓  Order placed successfully![/bold green]")
    console.print()


# ── Public interface (called from cli.py) ──────────────────────────────────


def collect_order_params(
    args_symbol:     str | None = None,
    args_side:       str | None = None,
    args_order_type: str | None = None,
    args_quantity:   str | None = None,
    args_price:      str | None = None,
) -> dict:
    """
    Interactively collect and validate order parameters.
    Pre-populates from CLI args when provided (non-interactive mode).
    Loops on validation error, re-prompting only the offending field.
    """
    _header()

    # Symbol
    symbol = args_symbol or Prompt.ask("[bold]Symbol[/bold]", default="BTCUSDT").strip().upper()

    # Side
    if args_side:
        side = args_side.upper()
    else:
        console.print()
        console.print("[bold]Side[/bold]")
        side = _pick("  Choose", SIDES)

    # Order type
    if args_order_type:
        order_type = args_order_type.upper()
    else:
        console.print()
        console.print("[bold]Order type[/bold]")
        order_type = _pick("  Choose", ORDER_TYPES)

    # Quantity
    quantity_raw = args_quantity or (console.print() or Prompt.ask("[bold]Quantity[/bold]"))

    # Price (only for LIMIT / STOP_MARKET)
    if order_type in ("LIMIT", "STOP_MARKET"):
        if args_price:
            price_raw = args_price
        else:
            label = "Limit price" if order_type == "LIMIT" else "Stop price"
            console.print()
            price_raw = Prompt.ask(f"[bold]{label}[/bold]")
    else:
        price_raw = None

    # Validate — loop until clean
    while True:
        try:
            return validate_all(symbol, side, order_type, quantity_raw, price_raw)
        except ValidationError as exc:
            logger.warning("Validation error: %s", exc)
            console.print(f"\n  [bold red]Validation error:[/bold red] {exc}\n")
            err = str(exc).lower()
            if "symbol"   in err:
                symbol       = Prompt.ask("[bold]Symbol[/bold]",   default=symbol)
            elif "side"   in err:
                side         = _pick("  Side", SIDES)
            elif "type"   in err:
                order_type   = _pick("  Order type", ORDER_TYPES)
            elif "quantity" in err:
                quantity_raw = Prompt.ask("[bold]Quantity[/bold]")
            elif "price"  in err:
                price_raw    = Prompt.ask("[bold]Price[/bold]")
            else:
                console.print("[red]Unexpected validation error — please restart.[/red]")
                sys.exit(1)


def confirm_order(params: dict) -> bool:
    console.print()
    _show_summary(params)
    return Confirm.ask("Proceed with this order?", default=False)


def show_order_result(response: dict) -> None:
    _show_response(response)


def show_error(message: str, code: int | None = None) -> None:
    prefix = f"[API {code}] " if code is not None else ""
    console.print(f"\n  [bold red]{prefix}{message}[/bold red]\n")


def show_connection_error(exc: Exception) -> None:
    console.print(f"\n  [bold red]Cannot connect to Binance Testnet:[/bold red] {exc}\n")