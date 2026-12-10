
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


class HFMAdapter(BrokerAdapter):
    """
    HFM broker adapter through the authenticated MT5 bridge.

    HFM account information is retrieved through MetaTrader 5.
    A separate Windows MT5 bridge is required.

    Live order execution remains disabled.
    """

    broker_type = BrokerType.HFM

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
                    "MT5 bridge did not confirm the HFM connection."
                )

            account = await self.mt5.get_account_snapshot()

            if not account.verified:
                raise BrokerConnectionError(
                    "HFM account verification failed."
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
                "HFM is not connected."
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
                "HFM is not connected."
            )

        return await self.mt5.get_market_price(symbol)

    async def get_order_status(
        self,
        broker_order_id: str,
    ) -> OrderResult:
        raise BrokerOrderError(
            "HFM order-status integration is not implemented."
        )

    async def place_order(
        self,
        order: OrderRequest,
    ) -> OrderResult:
        raise BrokerOrderError(
            "HFM order execution is disabled."
        )
