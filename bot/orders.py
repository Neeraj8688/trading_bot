"""
orders.py – Order placement logic layer.

Sits between the CLI and the raw BinanceFuturesClient:
  • Builds the correct parameter dict for each order type
  • Calls client.place_order()
  • Parses the response into an OrderResult dataclass
  • Logs every step at the right level
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .client import BinanceFuturesClient
from .logging_config import get_logger

logger = get_logger()


# ── Response model ─────────────────────────────────────────────────────────

@dataclass
class OrderResult:
    order_id: int
    symbol: str
    status: str
    side: str
    order_type: str
    orig_qty: str
    executed_qty: str
    avg_price: str
    raw: dict[str, Any] = field(repr=False)

    # Convenience ──────────────────────────────────────────────────────────

    def is_filled(self) -> bool:
        return self.status == "FILLED"

    def summary_lines(self) -> list[str]:
        lines = [
            f"  Order ID   : {self.order_id}",
            f"  Symbol     : {self.symbol}",
            f"  Side       : {self.side}",
            f"  Type       : {self.order_type}",
            f"  Status     : {self.status}",
            f"  Qty (orig) : {self.orig_qty}",
            f"  Qty (exec) : {self.executed_qty}",
            f"  Avg Price  : {self.avg_price if self.avg_price != '0' else 'N/A (pending)'}",
        ]
        return lines


def _parse_response(data: dict[str, Any]) -> OrderResult:
    return OrderResult(
        order_id=data.get("orderId", 0),
        symbol=data.get("symbol", ""),
        status=data.get("status", ""),
        side=data.get("side", ""),
        order_type=data.get("type", ""),
        orig_qty=data.get("origQty", "0"),
        executed_qty=data.get("executedQty", "0"),
        avg_price=data.get("avgPrice", "0"),
        raw=data,
    )


# ── Order helpers ──────────────────────────────────────────────────────────

def place_market_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: float,
) -> OrderResult:
    """Place a MARKET order."""
    params: dict[str, Any] = {
        "symbol": symbol,
        "side": side,
        "type": "MARKET",
        "quantity": quantity,
    }
    logger.info(
        "Placing MARKET order → symbol=%s side=%s qty=%s",
        symbol, side, quantity,
    )
    logger.debug("Request params: %s", params)
    data = client.place_order(**params)
    result = _parse_response(data)
    logger.info(
        "MARKET order placed → orderId=%s status=%s execQty=%s avgPrice=%s",
        result.order_id, result.status, result.executed_qty, result.avg_price,
    )
    return result


def place_limit_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: float,
    price: float,
    time_in_force: str = "GTC",
) -> OrderResult:
    """Place a LIMIT order."""
    params: dict[str, Any] = {
        "symbol": symbol,
        "side": side,
        "type": "LIMIT",
        "quantity": quantity,
        "price": price,
        "timeInForce": time_in_force,
    }
    logger.info(
        "Placing LIMIT order → symbol=%s side=%s qty=%s price=%s tif=%s",
        symbol, side, quantity, price, time_in_force,
    )
    logger.debug("Request params: %s", params)
    data = client.place_order(**params)
    result = _parse_response(data)
    logger.info(
        "LIMIT order placed → orderId=%s status=%s execQty=%s avgPrice=%s",
        result.order_id, result.status, result.executed_qty, result.avg_price,
    )
    return result


def place_stop_market_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: float,
    stop_price: float,
) -> OrderResult:
    """Place a STOP_MARKET order (bonus order type)."""
    params: dict[str, Any] = {
        "symbol": symbol,
        "side": side,
        "type": "STOP_MARKET",
        "quantity": quantity,
        "stopPrice": stop_price,
    }
    logger.info(
        "Placing STOP_MARKET order → symbol=%s side=%s qty=%s stopPrice=%s",
        symbol, side, quantity, stop_price,
    )
    logger.debug("Request params: %s", params)
    data = client.place_order(**params)
    result = _parse_response(data)
    logger.info(
        "STOP_MARKET order placed → orderId=%s status=%s",
        result.order_id, result.status,
    )
    return result
