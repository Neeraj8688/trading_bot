"""
validators.py – Input validation helpers.

All public functions raise ValueError with a human-readable message on
failure so that callers (CLI or tests) can surface them cleanly.
"""

from __future__ import annotations

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}


# ── Symbol ─────────────────────────────────────────────────────────────────

def validate_symbol(symbol: str) -> str:
    """Upper-case and sanity-check a trading symbol (e.g. BTCUSDT)."""
    sym = symbol.strip().upper()
    if len(sym) < 3 or not sym.isalpha():
        raise ValueError(
            f"Invalid symbol '{symbol}'. Expected something like 'BTCUSDT'."
        )
    return sym


# ── Side ───────────────────────────────────────────────────────────────────

def validate_side(side: str) -> str:
    s = side.strip().upper()
    if s not in VALID_SIDES:
        raise ValueError(
            f"Invalid side '{side}'. Must be one of: {', '.join(sorted(VALID_SIDES))}."
        )
    return s


# ── Order type ─────────────────────────────────────────────────────────────

def validate_order_type(order_type: str) -> str:
    ot = order_type.strip().upper()
    if ot not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{order_type}'. "
            f"Must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return ot


# ── Quantity ───────────────────────────────────────────────────────────────

def validate_quantity(quantity: str | float) -> float:
    try:
        qty = float(quantity)
    except (TypeError, ValueError):
        raise ValueError(f"Invalid quantity '{quantity}'. Must be a positive number.")
    if qty <= 0:
        raise ValueError(f"Quantity must be positive, got {qty}.")
    return qty


# ── Price ──────────────────────────────────────────────────────────────────

def validate_price(price: str | float | None, order_type: str) -> float | None:
    ot = order_type.strip().upper()
    if ot == "MARKET":
        if price is not None:
            # Silently ignore price for market orders – not an error
            pass
        return None
    # LIMIT and STOP_MARKET require a price
    if price is None:
        raise ValueError(
            f"A price is required for {ot} orders."
        )
    try:
        p = float(price)
    except (TypeError, ValueError):
        raise ValueError(f"Invalid price '{price}'. Must be a positive number.")
    if p <= 0:
        raise ValueError(f"Price must be positive, got {p}.")
    return p


# ── Stop price (STOP_MARKET) ───────────────────────────────────────────────

def validate_stop_price(stop_price: str | float | None, order_type: str) -> float | None:
    if order_type.upper() != "STOP_MARKET":
        return None
    if stop_price is None:
        raise ValueError("A stop-price is required for STOP_MARKET orders.")
    try:
        sp = float(stop_price)
    except (TypeError, ValueError):
        raise ValueError(f"Invalid stop-price '{stop_price}'. Must be a positive number.")
    if sp <= 0:
        raise ValueError(f"Stop-price must be positive, got {sp}.")
    return sp
