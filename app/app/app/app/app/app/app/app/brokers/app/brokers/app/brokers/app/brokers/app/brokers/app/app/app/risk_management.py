
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional


class RiskLimitError(Exception):
    """Raised when a trade violates a risk-management rule."""


@dataclass
class RiskSettings:
    max_risk_percent: Decimal = Decimal("2.0")
    max_daily_loss_percent: Decimal = Decimal("5.0")
    max_open_trades: int = 3
    max_account_exposure_percent: Decimal = Decimal("10.0")


@dataclass
class RiskDecision:
    approved: bool
    reason: str
    maximum_risk_amount: Decimal
    maximum_exposure_amount: Decimal


class RiskManager:
    """
    Conservative risk-control foundation.

    This module only evaluates trade risk.
    It does not place orders or guarantee profits.

    Live trading remains disabled elsewhere in the platform.
    """

    def __init__(self, settings: Optional[RiskSettings] = None):
        self.settings = settings or RiskSettings()

    def validate_settings(self) -> None:
        if not (
            Decimal("0") < self.settings.max_risk_percent <= Decimal("2")
        ):
            raise RiskLimitError(
                "Maximum risk per trade must be between 0% and 2%."
            )

        if not (
            Decimal("0") < self.settings.max_daily_loss_percent <= Decimal("5")
        ):
            raise RiskLimitError(
                "Daily loss limit must be between 0% and 5%."
            )

        if self.settings.max_open_trades < 1:
            raise RiskLimitError(
                "At least one open-trade slot must be configured."
            )

        if not (
            Decimal("0")
            < self.settings.max_account_exposure_percent
            <= Decimal("10")
        ):
            raise RiskLimitError(
                "Maximum account exposure must be between 0% and 10%."
            )

    def evaluate_trade(
        self,
        equity: Decimal,
        proposed_risk_amount: Decimal,
        proposed_exposure: Decimal,
        daily_loss_amount: Decimal,
        open_trade_count: int,
    ) -> RiskDecision:

        self.validate_settings()

        if equity <= Decimal("0"):
            raise RiskLimitError(
                "Account equity must be greater than zero."
            )

        if proposed_risk_amount <= Decimal("0"):
            raise RiskLimitError(
                "Proposed trade risk must be greater than zero."
            )

        if proposed_exposure <= Decimal("0"):
            raise RiskLimitError(
                "Proposed exposure must be greater than zero."
            )

        if daily_loss_amount < Decimal("0"):
            raise RiskLimitError(
                "Daily loss amount cannot be negative."
            )

        if open_trade_count < 0:
            raise RiskLimitError(
                "Open trade count cannot be negative."
            )

        maximum_risk = (
            equity
            * self.settings.max_risk_percent
            / Decimal("100")
        )

        maximum_exposure = (
            equity
            * self.settings.max_account_exposure_percent
            / Decimal("100")
        )

        daily_loss_limit = (
            equity
            * self.settings.max_daily_loss_percent
            / Decimal("100")
        )

        if daily_loss_amount >= daily_loss_limit:
            return RiskDecision(
                approved=False,
                reason="Daily loss limit reached. Trading must stop.",
                maximum_risk_amount=maximum_risk,
                maximum_exposure_amount=maximum_exposure,
            )

        if open_trade_count >= self.settings.max_open_trades:
            return RiskDecision(
                approved=False,
                reason="Maximum number of open trades reached.",
                maximum_risk_amount=maximum_risk,
                maximum_exposure_amount=maximum_exposure,
            )

        if proposed_risk_amount > maximum_risk:
            return RiskDecision(
                approved=False,
                reason="Proposed risk exceeds the per-trade risk limit.",
                maximum_risk_amount=maximum_risk,
                maximum_exposure_amount=maximum_exposure,
            )

        if proposed_exposure > maximum_exposure:
            return RiskDecision(
                approved=False,
                reason="Proposed exposure exceeds the account exposure limit.",
                maximum_risk_amount=maximum_risk,
                maximum_exposure_amount=maximum_exposure,
            )

        return RiskDecision(
            approved=True,
            reason="Trade passed the configured risk checks.",
            maximum_risk_amount=maximum_risk,
            maximum_exposure_amount=maximum_exposure,
        )


risk_manager = RiskManager()
