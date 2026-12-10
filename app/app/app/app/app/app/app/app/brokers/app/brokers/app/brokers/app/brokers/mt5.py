
import asyncio
import logging
from decimal import Decimal, InvalidOperation
from typing import Optional

import httpx

from app.brokers.base import (
    AccountMode,
    AccountSnapshot,
    BrokerAdapter,
    BrokerConnectionError,
    BrokerOrderError,
    BrokerType,
    OrderRequest,
    OrderResult,
)


logger = logging.getLogger(__name__)


class MT5Adapter(BrokerAdapter):
    """
    MT5 remote bridge adapter.

    This adapter communicates with a separately hosted MT5 bridge.
    The bridge must run on a Windows machine with MetaTrader 5 installed.

    This Python file does not pretend that Render Linux can run MT5.
    Order execution remains disabled.
    """

    broker_type = BrokerType.MT5

    LIVE_TRADING_ENABLED = False

    def __init__(
        self,
        account_mode,
        bridge_url: str,
        bridge_api_key: str,
        timeout: float = 15.0,
    ):
        super().__init__(account_mode)

        if not bridge_url or not bridge_api_key:
            raise BrokerConnectionError(
                "MT5 bridge URL and API key are required."
            )

        self.bridge_url = bridge_url.rstrip("/")
        self.bridge_api_key = bridge_api_key
        self.timeout = timeout
        self.client: Optional[httpx.AsyncClient] = None
        self._connected = False
        self._account_info = None

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.bridge_api_key}",
            "Content-Type": "application/json",
        }

    async def connect(self) -> bool:
        if self._connected and self.client:
            return True

        self.client = httpx.AsyncClient(
            base_url=self.bridge_url,
            headers=self._headers(),
            timeout=self.timeout,
        )

        try:
            response = await self.client.get("/health")
            response.raise_for_status()

            health = response.json()

            if health.get("status") != "ok":
                raise BrokerConnectionError(
                    "MT5 bridge did not confirm a healthy connection."
                )

            account_response = await self.client.get("/account")
            account_response.raise_for_status()

            account = account_response.json()

            if not account.get("connected"):
                raise BrokerConnectionError(
                    "MT5 bridge reports that no trading account is connected."
                )

            returned_mode = account.get("account_mode")

            if returned_mode != self.account_mode.value:
                raise BrokerConnectionError(
                    "The connected MT5 account mode does not match "
                    "the requested Demo or Live mode."
                )

            self._account_info = account
            self._connected = True

            return True

        except httpx.HTTPError as exc:
            await self.disconnect()
            raise BrokerConnectionError(
                f"MT5 bridge communication failed: {exc}"
            ) from exc

        except Exception:
            await self.disconnect()
            raise

    async def disconnect(self) -> None:
        if self.client:
            await self.client.aclose()

        self.client = None
        self._connected = False
        self._account_info = None

    async def get_account_snapshot(self) -> AccountSnapshot:
        if not self._connected or not self.client:
            raise BrokerConnectionError(
                "MT5 bridge is not connected."
            )

        try:
            response = await self.client.get("/account")
            response.raise_for_status()
            account = response.json()

            if not account.get("connected"):
                raise BrokerConnectionError(
                    "MT5 account is no longer connected."
                )

            if account.get("account_mode") != self.account_mode.value:
                raise BrokerConnectionError(
                    "MT5 account mode changed unexpectedly."
                )

            balance = Decimal(str(account["balance"]))
            equity = Decimal(str(account["equity"]))

            return AccountSnapshot(
                broker=self.broker_type.value,
                account_id=str(account["login"]),
                account_mode=self.account_mode.value,
                currency=str(account["currency"]),
                balance=balance,
                equity=equity,
                margin=(
                    Decimal(str(account["margin"]))
                    if account.get("margin") is not None
                    else None
                ),
                free_margin=(
                    Decimal(str(account["free_margin"]))
                    if account.get("free_margin") is not None
                    else None
                ),
                verified=True,
            )

        except (httpx.HTTPError, KeyError, InvalidOperation, TypeError) as exc:
            raise BrokerConnectionError(
                f"Unable to retrieve verified MT5 account data: {exc}"
            ) from exc

    async def get_market_price(self, symbol: str) -> Decimal:
        if not self._connected or not self.client:
            raise BrokerConnectionError(
                "MT5 bridge is not connected."
            )

        try:
            response = await self.client.get(
                "/market-price",
                params={"symbol": symbol},
            )
            response.raise_for_status()

            data = response.json()

            return Decimal(str(data["price"]))

        except (httpx.HTTPError, KeyError, InvalidOperation, TypeError) as exc:
            raise BrokerConnectionError(
                f"Unable to retrieve MT5 market price: {exc}"
            ) from exc

    async def get_order_status(
        self,
        broker_order_id: str,
    ) -> OrderResult:
        raise BrokerOrderError(
            "MT5 order-status integration is not implemented."
        )

    async def place_order(
        self,
        order: OrderRequest,
    ) -> OrderResult:
        raise BrokerOrderError(
            "MT5 order execution is disabled."
        )
