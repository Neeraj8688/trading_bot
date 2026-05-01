"""
client.py – Low-level Binance Futures Testnet REST client.

Handles:
  • HMAC-SHA256 request signing
  • Timestamp / recvWindow injection
  • HTTP request execution (requests)
  • Raw response logging (DEBUG) and error propagation
"""

from __future__ import annotations

import hashlib
import hmac
import time
from typing import Any
from urllib.parse import urlencode

import requests

from .logging_config import get_logger

logger = get_logger()

BASE_URL = "https://testnet.binancefuture.com"
RECV_WINDOW = 5_000          # milliseconds


class BinanceAPIError(Exception):
    """Raised when the Binance API returns an error payload."""

    def __init__(self, code: int, msg: str) -> None:
        self.code = code
        self.msg = msg
        super().__init__(f"Binance API error {code}: {msg}")


class BinanceFuturesClient:
    """Thin wrapper around the Binance USDT-M Futures REST API (testnet)."""

    def __init__(self, api_key: str, api_secret: str) -> None:
        if not api_key or not api_secret:
            raise ValueError("API key and secret must not be empty.")
        self._api_key = api_key
        self._api_secret = api_secret.encode()
        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self._api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.debug("BinanceFuturesClient initialised (testnet).")

    # ── Internal helpers ───────────────────────────────────────────────────

    def _sign(self, params: dict[str, Any]) -> dict[str, Any]:
        """Append timestamp + signature to *params* (mutates and returns it)."""
        params["timestamp"] = int(time.time() * 1_000)
        params["recvWindow"] = RECV_WINDOW
        query = urlencode(params)
        signature = hmac.new(
            self._api_secret, query.encode(), hashlib.sha256
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(
        self,
        method: str,
        endpoint: str,
        params: dict[str, Any] | None = None,
        signed: bool = True,
    ) -> dict[str, Any]:
        """Execute an HTTP request and return the parsed JSON body."""
        params = params or {}
        if signed:
            params = self._sign(params)

        url = BASE_URL + endpoint
        logger.debug("→ %s %s  params=%s", method.upper(), url, params)

        try:
            resp = self._session.request(
                method, url, params=params, timeout=10
            )
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network failure: %s", exc)
            raise ConnectionError(f"Could not reach Binance testnet: {exc}") from exc
        except requests.exceptions.Timeout:
            logger.error("Request timed out: %s %s", method, url)
            raise TimeoutError("Request to Binance testnet timed out.")

        logger.debug("← HTTP %s  body=%s", resp.status_code, resp.text[:500])

        try:
            data: dict = resp.json()
        except ValueError:
            logger.error("Non-JSON response: %s", resp.text[:200])
            raise ValueError("Received a non-JSON response from the server.")

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            raise BinanceAPIError(data["code"], data.get("msg", "unknown error"))

        return data

    # ── Public API ─────────────────────────────────────────────────────────

    def get_server_time(self) -> int:
        """Return the server timestamp (ms). Useful for clock-skew checks."""
        data = self._request("GET", "/fapi/v1/time", signed=False)
        return data["serverTime"]

    def get_exchange_info(self) -> dict:
        """Return exchange info (symbols, filters, etc.)."""
        return self._request("GET", "/fapi/v1/exchangeInfo", signed=False)

    def place_order(self, **params: Any) -> dict:
        """
        Place a futures order.  *params* are passed directly to
        POST /fapi/v1/order – caller is responsible for including all
        required fields (symbol, side, type, quantity, …).
        """
        return self._request("POST", "/fapi/v1/order", params=params)

    def get_order(self, symbol: str, order_id: int) -> dict:
        """Fetch the current status of an order."""
        return self._request(
            "GET", "/fapi/v1/order", params={"symbol": symbol, "orderId": order_id}
        )

    def cancel_order(self, symbol: str, order_id: int) -> dict:
        """Cancel an open order."""
        return self._request(
            "DELETE",
            "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
        )
