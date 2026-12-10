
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

from app.brokers.mt5 import MT5Adapter


class ExnessAdapter(BrokerAdapter):
    """
    Exness adapter through the MT5 bridge.

    Exness account access is handled through an authenticated
    MT5 terminal running on a separate Windows machine.

    This adapter does not invent a direct Exness API.
    """

    broker_type = BrokerType.EXNESS

    LIVE_TRADING_ENABLED = False

    def __init__(
        self,
        account_mode: AccountMode,
        bridge_url: str,
        bridge_api_key: str,
        timeout: float = 15.0,
    ):
        super().__init__(account_mode)

        self.mt5 = MT5Adapter(
            account_mode=account_mode,
            bridge_url=bridge_url,
            bridge_api_key=bridge_api_key,
            timeout=timeout,
        )

        self._connected = False

    async def connect(self) -> bool:
        try:
            connected = await self.mt5.connect()

            if not connected:
                raise BrokerConnectionError(
                    "MT5 bridge did not confirm the Exness connection."
                )

            account = await self.mt5.get_account_snapshot()

            if not account.verified:
                raise BrokerConnectionError(
                    "Exness account verification failed."
                )

            self._connected = True
            return True

        except Exception:
            await self.disconnect()
            raise

    async def disconnect(self) -> None:
        await self.mt5.disconnect()
        self._connected = False

    async def get_account_snapshot(self) -> AccountSnapshot:
        if not self._connected:
            raise BrokerConnectionError(
                "Exness is not connected."
            )

        snapshot = await self.mt5.get_account_snapshot()

        return AccountSnapshot(
            broker=self.broker_type.value,
            account_id=snapshot.account_id,
            account_mode=snapshot.account_mode,
            currency=snapshot.currency,
            balance=snapshot.balance,
            equity=snapshot.equity,
            margin=snapshot.margin,
            free_margin=snapshot.free_margin,
            verified=snapshot.verified,
        )

    async def get_market_price(self, symbol: str):
        if not self._connected:
            raise BrokerConnectionError(
                "Exness is not connected."
            )

        return await self.mt5.get_market_price(symbol)

    async def get_order_status(
        self,
        broker_order_id: str,
    ) -> OrderResult:
        raise BrokerOrderError(
            "Exness order-status integration is not implemented."
        )

    async def place_order(
        self,
        order: OrderRequest,
    ) -> OrderResult:
        raise BrokerOrderError(
            "Exness order execution is disabled."
        )
