
import asyncio
import json
import logging
from decimal import Decimal, InvalidOperation
from typing import Optional

import websockets
from websockets.exceptions import WebSocketException

from app.brokers.base import (
    AccountMode,
    AccountSnapshot,
    BrokerAdapter,
    BrokerAuthenticationError,
    BrokerConnectionError,
    BrokerOrderError,
    BrokerType,
    OrderRequest,
    OrderResult,
)


logger = logging.getLogger(__name__)


class DerivAdapter(BrokerAdapter):
    """
    Deriv WebSocket adapter foundation.

    Supports authenticated account verification and account balance
    retrieval. Trading execution remains disabled.
    """

    broker_type = BrokerType.DERIV

    DEMO_APP_ID = "1089"
    LIVE_TRADING_ENABLED = False

    def __init__(
        self,
        account_mode: AccountMode,
        api_token: str,
        app_id: Optional[str] = None,
        timeout: int = 15,
    ):
        super().__init__(account_mode)

        if not api_token or not api_token.strip():
            raise BrokerAuthenticationError(
                "A Deriv API token is required."
            )

        if account_mode == AccountMode.LIVE and self.LIVE_TRADING_ENABLED:
            raise BrokerOrderError(
                "Live trading is not enabled in this version."
            )

        self.api_token = api_token.strip()
        self.app_id = app_id or self.DEMO_APP_ID
        self.timeout = timeout

        self.websocket = None
        self._request_id = 0
        self._lock = asyncio.Lock()
        self._connected = False
        self._account_info = None

    def _next_request_id(self) -> int:
        self._request_id += 1
        return self._request_id

    async def _send(self, payload: dict) -> dict:
        if not self.websocket:
            raise BrokerConnectionError(
                "Deriv WebSocket is not connected."
            )

        async with self._lock:
            request_id = self._next_request_id()
            payload["req_id"] = request_id

            try:
                await self.websocket.send(json.dumps(payload))

                while True:
                    raw = await asyncio.wait_for(
                        self.websocket.recv(),
                        timeout=self.timeout,
                    )

                    response = json.loads(raw)

                    if response.get("req_id") != request_id:
                        continue

                    if "error" in response:
                        error = response["error"]
                        message = error.get(
                            "message",
                            "Unknown Deriv API error.",
                        )
                        raise BrokerAuthenticationError(message)

                    return response

            except asyncio.TimeoutError as exc:
                raise BrokerConnectionError(
                    "Deriv request timed out."
                ) from exc

            except WebSocketException as exc:
                self._connected = False
                raise BrokerConnectionError(
                    "Deriv WebSocket communication failed."
                ) from exc

            except json.JSONDecodeError as exc:
                raise BrokerConnectionError(
                    "Deriv returned an invalid response."
                ) from exc

    async def connect(self) -> bool:
        if self._connected and self.websocket:
            return True

        uri = (
            "wss://ws.derivws.com/websockets/v3"
            f"?app_id={self.app_id}"
        )

        try:
            self.websocket = await asyncio.wait_for(
                websockets.connect(
                    uri,
                    ping_interval=20,
                    ping_timeout=20,
                    close_timeout=10,
                ),
                timeout=self.timeout,
            )

            response = await self._send(
                {"authorize": self.api_token}
            )

            account = response.get("authorize")

            if not account:
                raise BrokerAuthenticationError(
                    "Deriv did not confirm account authorization."
                )

            self._account_info = account
            self._connected = True

            return True

        except Exception:
            await self.disconnect()
            raise

    async def disconnect(self) -> None:
        if self.websocket:
            try:
                await self.websocket.close()
            except Exception:
                logger.exception(
                    "Error closing Deriv WebSocket connection."
                )

        self.websocket = None
        self._connected = False
        self._account_info = None

    async def get_account_snapshot(self) -> AccountSnapshot:
        if not self._connected:
            raise BrokerConnectionError(
                "Connect to Deriv before requesting account information."
            )

        response = await self._send({"balance": 1})
        balance_data = response.get("balance")

        if not balance_data:
            raise BrokerConnectionError(
                "Deriv did not return account balance information."
            )

        try:
            balance = Decimal(str(balance_data["balance"]))
        except (KeyError, InvalidOperation, TypeError) as exc:
            raise BrokerConnectionError(
                "Deriv returned an invalid balance."
            ) from exc

        login_id = str(
            self._account_info.get("loginid", "")
        )

        currency = str(
            balance_data.get("currency", "")
        )

        return AccountSnapshot(
            broker=self.broker_type.value,
            account_id=login_id,
            account_mode=self.account_mode.value,
            currency=currency,
            balance=balance,
            equity=balance,
            verified=True,
        )

    async def get_market_price(self, symbol: str) -> Decimal:
        if not self._connected:
            raise BrokerConnectionError(
                "Connect to Deriv before requesting market prices."
            )

        response = await self._send(
            {
                "ticks": symbol,
                "subscribe": 0,
            }
        )

        tick = response.get("tick")

        if not tick or "quote" not in tick:
            raise BrokerConnectionError(
                "Deriv did not return a valid market price."
            )

        try:
            return Decimal(str(tick["quote"]))
        except InvalidOperation as exc:
            raise BrokerConnectionError(
                "Deriv returned an invalid market price."
            ) from exc

    async def get_order_status(
        self,
        broker_order_id: str,
    ) -> OrderResult:
        raise BrokerOrderError(
            "Deriv order-status integration has not been implemented."
        )

    async def place_order(
        self,
        order: OrderRequest,
    ) -> OrderResult:
        raise BrokerOrderError(
            "Deriv order execution is disabled. Demo testing "
            "and explicit live authorization are required first."
        )

