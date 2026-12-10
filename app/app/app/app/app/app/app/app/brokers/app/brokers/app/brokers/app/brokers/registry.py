
from typing import Dict, Type

from app.brokers.base import (
    BrokerAdapter,
    BrokerType,
    AccountMode,
    BrokerConnectionError,
)

from app.brokers.deriv import DerivAdapter
from app.brokers.binance import BinanceAdapter
from app.brokers.mt5 import MT5Adapter
from app.brokers.exness import ExnessAdapter
from app.brokers.hfm import HFMAdapter


BROKER_ADAPTERS: Dict[BrokerType, Type[BrokerAdapter]] = {
    BrokerType.DERIV: DerivAdapter,
    BrokerType.BINANCE: BinanceAdapter,
    BrokerType.MT5: MT5Adapter,
    BrokerType.EXNESS: ExnessAdapter,
    BrokerType.HFM: HFMAdapter,
}


def get_supported_brokers() -> list:
    return [
        {
            "broker": broker.value,
            "available": True,
            "live_trading_enabled": False,
        }
        for broker in BROKER_ADAPTERS
    ]


def create_broker_adapter(
    broker: str,
    account_mode: AccountMode,
    credentials: dict,
) -> BrokerAdapter:
    """
    Creates the appropriate broker adapter.

    Credentials are passed in by the secure connection layer.
    Never hardcode API keys or passwords here.
    """

    try:
        broker_type = BrokerType(broker.lower())
    except ValueError as exc:
        raise BrokerConnectionError(
            f"Unsupported broker: {broker}"
        ) from exc

    adapter_class = BROKER_ADAPTERS.get(broker_type)

    if not adapter_class:
        raise BrokerConnectionError(
            f"No adapter registered for {broker}."
        )

    if broker_type == BrokerType.DERIV:
        return DerivAdapter(
            account_mode=account_mode,
            api_token=credentials["api_token"],
            app_id=credentials.get("app_id"),
        )

    if broker_type == BrokerType.BINANCE:
        return BinanceAdapter(
            account_mode=account_mode,
            api_key=credentials["api_key"],
            api_secret=credentials["api_secret"],
            testnet=credentials.get("testnet", True),
        )

    if broker_type in (
        BrokerType.MT5,
        BrokerType.EXNESS,
        BrokerType.HFM,
    ):
        common = {
            "account_mode": account_mode,
            "bridge_url": credentials["bridge_url"],
            "bridge_api_key": credentials["bridge_api_key"],
            "timeout": credentials.get("timeout", 15.0),
        }

        return adapter_class(**common)

    raise BrokerConnectionError(
        "Broker adapter configuration is incomplete."
    )
