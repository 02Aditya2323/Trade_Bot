"""Low-level Binance Futures Testnet REST client."""
from __future__ import annotations

import hashlib
import hmac
import time
from typing import Any
from urllib.parse import urlencode

import requests

from .logging_config import setup_logging

BASE_URL = "https://testnet.binancefuture.com"

logger = setup_logging()


class BinanceAPIError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code}: {message}")


class BinanceClient:
    """Thin wrapper around Binance Futures Testnet REST endpoints."""

    def __init__(self, api_key: str, api_secret: str, base_url: str = BASE_URL):
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must not be empty.")
        self.api_key = api_key
        self.api_secret = api_secret.encode()
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update(
            {
                "X-MBX-APIKEY": self.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.debug("BinanceClient initialised (base_url=%s)", self.base_url)

    # ------------------------------------------------------------------ #
    #  Internal helpers                                                    #
    # ------------------------------------------------------------------ #

    def _sign(self, params: dict) -> str:
        query = urlencode(params)
        signature = hmac.new(self.api_secret, query.encode(), hashlib.sha256).hexdigest()
        return signature

    def _get(self, path: str, params: dict | None = None, signed: bool = False) -> Any:
        params = params or {}
        if signed:
            params["timestamp"] = int(time.time() * 1000)
            params["signature"] = self._sign(params)
        url = f"{self.base_url}{path}"
        logger.debug("GET %s params=%s", url, {k: v for k, v in params.items() if k != "signature"})
        try:
            resp = self.session.get(url, params=params, timeout=10)
        except requests.RequestException as exc:
            logger.error("Network error on GET %s: %s", url, exc)
            raise
        return self._handle_response(resp)

    def _post(self, path: str, params: dict, signed: bool = True) -> Any:
        if signed:
            params["timestamp"] = int(time.time() * 1000)
            params["signature"] = self._sign(params)
        url = f"{self.base_url}{path}"
        logger.debug(
            "POST %s params=%s",
            url,
            {k: v for k, v in params.items() if k != "signature"},
        )
        try:
            resp = self.session.post(url, data=params, timeout=10)
        except requests.RequestException as exc:
            logger.error("Network error on POST %s: %s", url, exc)
            raise
        return self._handle_response(resp)

    @staticmethod
    def _handle_response(resp: requests.Response) -> Any:
        logger.debug("Response HTTP %s: %s", resp.status_code, resp.text[:500])
        try:
            data = resp.json()
        except ValueError:
            resp.raise_for_status()
            return resp.text

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            raise BinanceAPIError(data["code"], data.get("msg", "Unknown error"))

        resp.raise_for_status()
        return data

    # ------------------------------------------------------------------ #
    #  Public API methods                                                  #
    # ------------------------------------------------------------------ #

    def get_server_time(self) -> int:
        """Return server timestamp in milliseconds."""
        data = self._get("/fapi/v1/time")
        return data["serverTime"]

    def get_exchange_info(self) -> dict:
        return self._get("/fapi/v1/exchangeInfo")

    def get_account(self) -> dict:
        return self._get("/fapi/v2/account", signed=True)

    def place_order(self, **kwargs) -> dict:
        """
        Place a futures order. Accepts kwargs matching Binance API params:
        symbol, side, type, quantity, price, timeInForce, stopPrice, etc.
        """
        return self._post("/fapi/v1/order", params=dict(kwargs))

    def get_order(self, symbol: str, order_id: int) -> dict:
        return self._get("/fapi/v1/order", params={"symbol": symbol, "orderId": order_id}, signed=True)
