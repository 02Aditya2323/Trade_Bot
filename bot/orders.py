"""Order placement logic — sits between client.py and the CLI."""
from __future__ import annotations

import json
from typing import Any

from .client import BinanceClient, BinanceAPIError
from .logging_config import setup_logging

logger = setup_logging()


def _build_order_params(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float | None,
) -> dict:
    params: dict[str, Any] = {
        "symbol": symbol,
        "side": side,
        "type": order_type,
        "quantity": quantity,
    }
    if order_type == "LIMIT":
        if price is None:
            raise ValueError("price is required for LIMIT orders")
        params["price"] = price
        params["timeInForce"] = "GTC"
    elif order_type == "STOP_MARKET":
        if price is None:
            raise ValueError("stopPrice is required for STOP_MARKET orders")
        params["stopPrice"] = price
    return params


def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float | None = None,
) -> dict:
    """
    Build and submit an order.  Returns the raw API response dict.
    Raises BinanceAPIError or requests.RequestException on failure.
    """
    params = _build_order_params(symbol, side, order_type, quantity, price)

    logger.info(
        "Placing order | symbol=%s side=%s type=%s qty=%s price=%s",
        symbol,
        side,
        order_type,
        quantity,
        price if price is not None else "N/A",
    )
    logger.debug("Order request params: %s", json.dumps(params))

    try:
        response = client.place_order(**params)
        logger.info(
            "Order accepted | orderId=%s status=%s executedQty=%s avgPrice=%s",
            response.get("orderId"),
            response.get("status"),
            response.get("executedQty"),
            response.get("avgPrice", "N/A"),
        )
        logger.debug("Full order response: %s", json.dumps(response))
        return response

    except BinanceAPIError as exc:
        logger.error("API error placing order: %s", exc)
        raise
    except Exception as exc:
        logger.error("Unexpected error placing order: %s", exc)
        raise


def format_order_summary(params: dict) -> str:
    """Return a human-readable pre-submission summary."""
    lines = [
        "─" * 50,
        "  ORDER REQUEST SUMMARY",
        "─" * 50,
        f"  Symbol     : {params['symbol']}",
        f"  Side       : {params['side']}",
        f"  Type       : {params['order_type']}",
        f"  Quantity   : {params['quantity']}",
    ]
    if params.get("price") is not None:
        label = "Stop Price" if params["order_type"] == "STOP_MARKET" else "Price"
        lines.append(f"  {label:<11}: {params['price']}")
    lines.append("─" * 50)
    return "\n".join(lines)


def format_order_response(response: dict) -> str:
    """Return a human-readable post-submission result."""
    lines = [
        "─" * 50,
        "  ORDER RESPONSE",
        "─" * 50,
        f"  Order ID   : {response.get('orderId', 'N/A')}",
        f"  Status     : {response.get('status', 'N/A')}",
        f"  Exec Qty   : {response.get('executedQty', 'N/A')}",
        f"  Avg Price  : {response.get('avgPrice', 'N/A')}",
        f"  Client OID : {response.get('clientOrderId', 'N/A')}",
        f"  Update Time: {response.get('updateTime', 'N/A')}",
        "─" * 50,
    ]
    return "\n".join(lines)
