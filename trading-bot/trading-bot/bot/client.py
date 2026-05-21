"""
Binance Futures Testnet client wrapper.

Handles authentication (HMAC-SHA256), request signing, and raw HTTP
communication with the Binance Futures Testnet REST API.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import time
from typing import Any
from urllib.parse import urlencode

import requests
from dotenv import load_dotenv

from bot.logging_config import get_logger

load_dotenv()

logger = get_logger(__name__)

TESTNET_BASE_URL = "https://testnet.binancefuture.com"
DEFAULT_TIMEOUT = 10  # seconds


class BinanceAPIError(Exception):
    """Raised when Binance returns a non-200 response or an error payload."""

    def __init__(self, code: int, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code}: {message}")


class BinanceFuturesClient:
    """
    Lightweight wrapper around the Binance Futures Testnet REST API.

    Attributes:
        base_url: Base URL for all requests.
        session: Persistent requests.Session for connection reuse.
    """

    def __init__(self) -> None:
        api_key = os.getenv("BINANCE_TESTNET_API_KEY")
        api_secret = os.getenv("BINANCE_TESTNET_API_SECRET")

        if not api_key or not api_secret:
            raise ValueError(
                "Missing Binance Testnet API credentials. "
                "Set BINANCE_TESTNET_API_KEY and BINANCE_TESTNET_API_SECRET "
                "in your .env file."
            )

        self._api_key: str = api_key
        self._api_secret: str = api_secret
        self.base_url: str = TESTNET_BASE_URL

        self.session = requests.Session()
        self.session.headers.update(
            {
                "X-MBX-APIKEY": self._api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )

        logger.info("Binance Futures Testnet client initialised (base_url=%s)", self.base_url)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _sign(self, params: dict) -> dict:
        """
        Append HMAC-SHA256 signature and timestamp to a parameter dict.

        Args:
            params: Request parameters (modified in-place).

        Returns:
            The same dict with 'timestamp' and 'signature' added.
        """
        params["timestamp"] = int(time.time() * 1000)
        query_string = urlencode(params)
        signature = hmac.new(
            self._api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(
        self,
        method: str,
        endpoint: str,
        params: dict | None = None,
        signed: bool = False,
    ) -> Any:
        """
        Execute an HTTP request and return the parsed JSON response.

        Args:
            method: HTTP method ('GET', 'POST', 'DELETE', …).
            endpoint: API path, e.g. '/fapi/v1/order'.
            params: Query / body parameters.
            signed: Whether to attach an HMAC signature.

        Returns:
            Parsed JSON response (dict or list).

        Raises:
            BinanceAPIError: On non-200 HTTP status or Binance error payload.
            requests.exceptions.RequestException: On network failures.
        """
        params = params or {}
        if signed:
            params = self._sign(params)

        url = f"{self.base_url}{endpoint}"

        logger.debug(
            "→ %s %s | params=%s",
            method.upper(),
            endpoint,
            {k: v for k, v in params.items() if k != "signature"},
        )

        try:
            if method.upper() == "GET":
                response = self.session.get(url, params=params, timeout=DEFAULT_TIMEOUT)
            elif method.upper() == "POST":
                response = self.session.post(url, data=params, timeout=DEFAULT_TIMEOUT)
            elif method.upper() == "DELETE":
                response = self.session.delete(url, params=params, timeout=DEFAULT_TIMEOUT)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

            logger.debug(
                "← %s %s | status=%d | body=%s",
                method.upper(),
                endpoint,
                response.status_code,
                response.text[:500],
            )

            data = response.json()

        except requests.exceptions.ConnectionError as exc:
            logger.error("Network connection error: %s", exc)
            raise
        except requests.exceptions.Timeout:
            logger.error("Request timed out after %ds: %s %s", DEFAULT_TIMEOUT, method, url)
            raise
        except requests.exceptions.RequestException as exc:
            logger.error("Unexpected network error: %s", exc)
            raise

        # Binance error payloads have a numeric 'code' key (always negative)
        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            raise BinanceAPIError(code=data["code"], message=data.get("msg", "Unknown error"))

        if not response.ok:
            raise BinanceAPIError(
                code=response.status_code,
                message=f"HTTP {response.status_code}: {response.text[:200]}",
            )

        return data

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def ping(self) -> bool:
        """
        Test connectivity to the Binance Futures Testnet.

        Returns:
            True if the server responds.
        """
        self._request("GET", "/fapi/v1/ping")
        logger.info("Ping successful.")
        return True

    def get_server_time(self) -> int:
        """
        Return the Binance server time in milliseconds.

        Returns:
            Server time as a Unix timestamp in ms.
        """
        data = self._request("GET", "/fapi/v1/time")
        return data["serverTime"]

    def get_exchange_info(self, symbol: str | None = None) -> dict:
        """
        Retrieve exchange trading rules and symbol information.

        Args:
            symbol: Optional symbol to filter results.

        Returns:
            Exchange info dict.
        """
        params = {"symbol": symbol} if symbol else {}
        return self._request("GET", "/fapi/v1/exchangeInfo", params=params)

    def get_account_balance(self) -> list[dict]:
        """
        Retrieve futures account balance information.

        Returns:
            List of asset balance dicts.
        """
        return self._request("GET", "/fapi/v2/balance", signed=True)

    def place_order(self, order_params: dict) -> dict:
        """
        Submit a new futures order.

        Args:
            order_params: Order parameters (symbol, side, type, quantity, etc.).

        Returns:
            Order response dict from Binance.

        Raises:
            BinanceAPIError: On API-level errors.
        """
        return self._request("POST", "/fapi/v1/order", params=order_params, signed=True)

    def get_order(self, symbol: str, order_id: int) -> dict:
        """
        Query a specific order by ID.

        Args:
            symbol: Trading pair symbol.
            order_id: Binance order ID.

        Returns:
            Order detail dict.
        """
        params = {"symbol": symbol, "orderId": order_id}
        return self._request("GET", "/fapi/v1/order", params=params, signed=True)

    def cancel_order(self, symbol: str, order_id: int) -> dict:
        """
        Cancel an open order.

        Args:
            symbol: Trading pair symbol.
            order_id: Binance order ID.

        Returns:
            Cancellation response dict.
        """
        params = {"symbol": symbol, "orderId": order_id}
        return self._request("DELETE", "/fapi/v1/order", params=params, signed=True)
