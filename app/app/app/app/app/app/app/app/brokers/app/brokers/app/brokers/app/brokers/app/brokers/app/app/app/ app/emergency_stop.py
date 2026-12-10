
import asyncio
import logging
from datetime import datetime, timezone
from typing import Optional


logger = logging.getLogger(__name__)


class EmergencyStop:
    """
    Central emergency stop controller.

    Starts in the STOPPED state.
    Trading must remain disabled until a separate,
    tested authorization system is implemented.

    This controller does not close existing broker positions.
    """

    def __init__(self):
        self._active = True
        self._reason = "System startup: trading disabled."
        self._activated_at = datetime.now(timezone.utc)
        self._lock = asyncio.Lock()

    async def activate(self, reason: str) -> dict:
        async with self._lock:
            self._active = True
            self._reason = reason.strip() or "Emergency stop activated."
            self._activated_at = datetime.now(timezone.utc)

            logger.critical(
                "EMERGENCY STOP ACTIVATED: %s",
                self._reason,
            )

            return self.status()

    async def reset(self, authorized: bool = False) -> dict:
        """
        Reset is blocked unless a future authorization system
        explicitly confirms permission.

        Even a reset does not enable live trading.
        """

        async with self._lock:
            if not authorized:
                return {
                    "active": True,
                    "reset": False,
                    "reason": "Authorized reset is required.",
                }

            self._active = True
            self._reason = (
                "Reset requested, but trading remains disabled "
                "until the separate trading authorization system is implemented."
            )
            self._activated_at = datetime.now(timezone.utc)

            return self.status()

    def is_active(self) -> bool:
        return self._active

    def trading_allowed(self) -> bool:
        return False

    def status(self) -> dict:
        return {
            "active": self._active,
            "trading_allowed": False,
            "reason": self._reason,
            "activated_at": self._activated_at.isoformat(),
        }


emergency_stop = EmergencyStop()
