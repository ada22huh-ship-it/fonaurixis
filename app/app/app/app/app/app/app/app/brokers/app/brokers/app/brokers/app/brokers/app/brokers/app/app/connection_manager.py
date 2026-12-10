
import asyncio
import logging
from typing import Dict, Optional

from app.brokers.base import (
    AccountMode,
    AccountSnapshot,
    BrokerAdapter,
    BrokerConnectionError,
)
from app.brokers.registry import create_broker_adapter


logger = logging.getLogger(__name__)


class ConnectionManager:
    """
    Manages broker adapter instances and their connection lifecycle.

    Instances are kept in memory for this application process.
    Credentials must be decrypted by the secure credential layer
    before being passed to this manager.
    """

    def __init__(self):
        self._connections: Dict[str, BrokerAdapter] = {}
        self._locks: Dict[str, asyncio.Lock] = {}

    def _get_lock(self, connection_id: str) -> asyncio.Lock:
        if connection_id not in self._locks:
            self._locks[connection_id] = asyncio.Lock()

        return self._locks[connection_id]

    async def connect(
        self,
        connection_id: str,
        broker: str,
        account_mode: AccountMode,
        credentials: dict,
    ) -> bool:
        if not connection_id:
            raise BrokerConnectionError(
                "A connection ID is required."
            )

        lock = self._get_lock(connection_id)

        async with lock:
            existing = self._connections.get(connection_id)

            if existing:
                await existing.disconnect()
                self._connections.pop(connection_id, None)

            adapter = create_broker_adapter(
                broker=broker,
                account_mode=account_mode,
                credentials=credentials,
            )

            try:
                connected = await adapter.connect()

                if not connected:
                    await adapter.disconnect()
                    raise BrokerConnectionError(
                        "Broker did not confirm a connection."
                    )

                # Confirm that the account can actually be queried.
                snapshot = await adapter.get_account_snapshot()

                if not snapshot.verified:
                    await adapter.disconnect()
                    raise BrokerConnectionError(
                        "Broker account verification failed."
                    )

                self._connections[connection_id] = adapter
                return True

            except Exception:
                await adapter.disconnect()
                raise

    async def disconnect(self, connection_id: str) -> bool:
        lock = self._get_lock(connection_id)

        async with lock:
            adapter = self._connections.pop(
                connection_id,
                None,
            )

            if not adapter:
                return False

            await adapter.disconnect()
            return True

    async def get_account_snapshot(
        self,
        connection_id: str,
    ) -> AccountSnapshot:
        adapter = self._connections.get(connection_id)

        if not adapter:
            raise BrokerConnectionError(
                "No active broker connection was found."
            )

        return await adapter.get_account_snapshot()

    async def get_market_price(
        self,
        connection_id: str,
        symbol: str,
    ):
        adapter = self._connections.get(connection_id)

        if not adapter:
            raise BrokerConnectionError(
                "No active broker connection was found."
            )

        return await adapter.get_market_price(symbol)

    def is_connected(self, connection_id: str) -> bool:
        return connection_id in self._connections

    async def disconnect_all(self) -> None:
        connection_ids = list(self._connections.keys())

        for connection_id in connection_ids:
            try:
                await self.disconnect(connection_id)
            except Exception:
                logger.exception(
                    "Failed to disconnect broker connection %s",
                    connection_id,
                )


connection_manager = ConnectionManager()
