
import logging
from datetime import datetime, timezone
from decimal import Decimal
from typing import Dict

from app.connection_manager import connection_manager
from app.brokers.base import BrokerConnectionError


logger = logging.getLogger(__name__)


class MarketDataService:
    """
    Retrieves market prices from authenticated broker connections.

    This service does not invent prices or generate simulated
    market data. If no broker is connected, it returns an error.
    """

    def __init__(self):
        self._last_prices: Dict[str, dict] = {}

    async def get_price(
        self,
        connection_id: str,
        symbol: str,
    ) -> dict:
        if not connection_manager.is_connected(connection_id):
            raise BrokerConnectionError(
                "A verified broker connection is required for market data."
            )

        if not symbol or not symbol.strip():
            raise ValueError("A market symbol is required.")

        normalized_symbol = symbol.strip()

        price: Decimal = await connection_manager.get_market_price(
            connection_id,
            normalized_symbol,
        )

        if price <= Decimal("0"):
            raise BrokerConnectionError(
                "Broker returned a non-positive market price."
            )

        result = {
            "connection_id": connection_id,
            "symbol": normalized_symbol,
            "price": str(price),
            "source": "connected_broker",
            "verified": True,
            "received_at": datetime.now(timezone.utc).isoformat(),
        }

        self._last_prices[
            f"{connection_id}:{normalized_symbol}"
        ] = result

        return result

    def get_cached_price(
        self,
        connection_id: str,
        symbol: str,
    ):
        """
        Return the last received price for display purposes only.

        Cached prices may be stale and must never be used alone
        to authorize a trade.
        """

        key = f"{connection_id}:{symbol.strip()}"

        return self._last_prices.get(key)

    def clear_connection_cache(
        self,
        connection_id: str,
    ) -> None:
        prefix = f"{connection_id}:"

        keys = [
            key
            for key in self._last_prices
            if key.startswith(prefix)
        ]

        for key in keys:
            self._last_prices.pop(key, None)


market_data_service = MarketDataService()
