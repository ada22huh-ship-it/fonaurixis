
import logging
from decimal import Decimal, InvalidOperation

from binance import AsyncClient
from binance.exceptions import BinanceAPIException, BinanceRequestException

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


class BinanceAdapter(BrokerAdapter):
    """
    Binance account adapter.

    Supports authenticated account connection, balance retrieval
    and market-price retrieval.

    Order execution is deliberately disabled.
    """

    broker_type = BrokerType.BINANCE

    LIVE_TRADING_ENABLED = False

    def __init__(
        self,
        account_mode: AccountMode,
        api_key: str,
        api_secret: str,
        testnet: bool = True,
    ):
        super().__init__(account_mode)

        if not api_key or not api_secret:
            raise BrokerAuthenticationError(
                "Binance API key and secret are required."
            )

        self.api_key = api_key
        self.api_secret = api_secret
        self.testnet = testnet

        self.client = None
        self._connected = False
        self._account_info = None

    async def connect(self) -> bool:
        if self._connected and self.client:
            return True

        try:
            self.client = await AsyncClient.create(
                api_key=self.api_key,
                api_secret=self.api_secret,
                testnet=self.testnet,
            )

            account = await self.client.get_account()

            if not account:
                raise BrokerAuthenticationError(
                    "Binance did not confirm account authentication."
                )

            self._account_info = account
            self._connected = True

            return True

        except (BinanceAPIException, BinanceRequestException) as exc:
            await self.disconnect()
            raise BrokerAuthenticationError(
                f"Binance authentication failed: {exc}"
            ) from exc

        except Exception as exc:
            await self.disconnect()
            raise BrokerConnectionError(
                f"Unable to connect to Binance: {exc}"
            ) from exc

    async def disconnect(self) -> None:
        if self.client:
            try:
                await self.client.close_connection()
            except Exception:
                logger.exception(
                    "Error closing Binance connection."
                )

        self.client = None
        self._connected = False
        self._account_info = None

    async def get_account_snapshot(self) -> AccountSnapshot:
        if not self._connected or not self.client:
            raise BrokerConnectionError(
                "Connect to Binance before requesting account information."
            )

        try:
            account = await self.client.get_account()
            balances = account.get("balances", [])

            total_value = Decimal("0")

            # Binance returns balances in many currencies.
            # Summing them directly would be financially incorrect.
            # Therefore, this adapter reports the USDT balance only.
            usdt_balance = next(
                (
                    item
                    for item in balances
                    if item.get("asset") == "USDT"
                ),
                None,
            )

            if usdt_balance:
                total_value = Decimal(
                    str(usdt_balance.get("free", "0"))
                ) + Decimal(
                    str(usdt_balance.get("locked", "0"))
                )

            return AccountSnapshot(
                broker=self.broker_type.value,
                account_id=str(
                    account.get("uid", "binance-account")
                ),
                account_mode=self.account_mode.value,
                currency="USDT",
                balance=total_value,
                equity=total_value,
                verified=True,
            )

        except (BinanceAPIException, BinanceRequestException) as exc:
            raise BrokerConnectionError(
                f"Unable to retrieve Binance account: {exc}"
            ) from exc

        except (InvalidOperation, TypeError, ValueError) as exc:
            raise BrokerConnectionError(
                "Binance returned invalid balance information."
            ) from exc

    async def get_market_price(self, symbol: str) -> Decimal:
        if not self._connected or not self.client:
            raise BrokerConnectionError(
                "Connect to Binance before requesting market prices."
            )

        try:
            result = await self.client.get_symbol_ticker(
                symbol=symbol.upper()
            )

            return Decimal(str(result["price"]))

        except (BinanceAPIException, BinanceRequestException) as exc:
            raise BrokerConnectionError(
                f"Unable to retrieve Binance market price: {exc}"
            ) from exc

        except (KeyError, InvalidOperation, TypeError) as exc:
            raise BrokerConnectionError(
                "Binance returned an invalid market price."
            ) from exc

    async def get_order_status(
        self,
        broker_order_id: str,
    ) -> OrderResult:
        raise BrokerOrderError(
            "Binance order-status integration is not implemented."
        )

    async def place_order(
        self,
        order: OrderRequest,
    ) -> OrderResult:
        raise BrokerOrderError(
            "Binance order execution is disabled."
        )
