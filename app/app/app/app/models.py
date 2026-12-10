
"""
FONAURIXIS MEGALODON
FALCON MASTER EDITION

Database models for users, broker accounts,
trades, subscriptions, payments and audit logs.
"""

import uuid

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)

from sqlalchemy.orm import relationship

from app.database import Base


def generate_id():
    return str(uuid.uuid4())


def utc_now():
    return datetime.now(timezone.utc)


# ============================================================
# USER MODEL
# ============================================================

class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=generate_id)

    email = Column(String(255), unique=True, index=True, nullable=False)

    phone_number = Column(String(30), unique=True, nullable=True)

    password_hash = Column(String(255), nullable=True)

    full_name = Column(String(150), nullable=True)

    authentication_provider = Column(
        String(30),
        nullable=False,
        default="email",
    )

    is_active = Column(Boolean, default=True, nullable=False)

    is_admin = Column(Boolean, default=False, nullable=False)

    email_verified = Column(Boolean, default=False, nullable=False)

    phone_verified = Column(Boolean, default=False, nullable=False)

    created_at = Column(DateTime(timezone=True), default=utc_now)

    updated_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
    )

    broker_accounts = relationship(
        "BrokerAccount",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    trades = relationship(
        "Trade",
        back_populates="user",
    )

    subscription = relationship(
        "Subscription",
        back_populates="user",
        uselist=False,
    )


# ============================================================
# BROKER ACCOUNT MODEL
# ============================================================

class BrokerAccount(Base):
    __tablename__ = "broker_accounts"

    id = Column(String(36), primary_key=True, default=generate_id)

    user_id = Column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    broker = Column(String(30), nullable=False)

    account_mode = Column(String(10), nullable=False)

    account_id = Column(String(150), nullable=True)

    broker_server = Column(String(150), nullable=True)

    account_currency = Column(String(20), nullable=True)

    account_balance = Column(Float, nullable=True)

    account_equity = Column(Float, nullable=True)

    connection_status = Column(
        String(30),
        default="needs_setup",
        nullable=False,
    )

    encrypted_credentials = Column(Text, nullable=True)

    last_connected_at = Column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at = Column(DateTime(timezone=True), default=utc_now)

    updated_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
    )

    user = relationship(
        "User",
        back_populates="broker_accounts",
    )

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "broker",
            "account_mode",
            "account_id",
            name="uq_user_broker_mode_account",
        ),
        Index(
            "ix_broker_connection_status",
            "connection_status",
        ),
    )


# ============================================================
# TRADE MODEL
# ============================================================

class Trade(Base):
    __tablename__ = "trades"

    id = Column(String(36), primary_key=True, default=generate_id)

    user_id = Column(
        String(36),
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    broker_account_id = Column(
        String(36),
        ForeignKey("broker_accounts.id"),
        nullable=True,
        index=True,
    )

    broker = Column(String(30), nullable=False)

    account_mode = Column(String(10), nullable=False)

    instrument = Column(String(100), nullable=False)

    direction = Column(String(10), nullable=False)

    order_type = Column(String(30), nullable=False)

    broker_order_id = Column(String(150), nullable=True)

    idempotency_key = Column(String(100), unique=True, nullable=False)

    quantity = Column(Float, nullable=True)

    entry_price = Column(Float, nullable=True)

    exit_price = Column(Float, nullable=True)

    stop_loss = Column(Float, nullable=True)

    take_profit = Column(Float, nullable=True)

    profit_loss = Column(Float, nullable=True)

    currency = Column(String(20), nullable=True)

    status = Column(
        String(30),
        default="pending",
        nullable=False,
    )

    created_at = Column(DateTime(timezone=True), default=utc_now)

    closed_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship(
        "User",
        back_populates="trades",
    )

    __table_args__ = (
        Index("ix_trade_user_created", "user_id", "created_at"),
        Index("ix_trade_status", "status"),
    )


# ============================================================
# SUBSCRIPTION MODEL
# ============================================================

class Subscription(Base):
    __tablename__ = "subscriptions"

    id = Column(String(36), primary_key=True, default=generate_id)

    user_id = Column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )

    plan = Column(String(30), nullable=True)

    status = Column(
        String(30),
        default="inactive",
        nullable=False,
    )

    subscription_amount = Column(Float, nullable=True)

    service_fee = Column(Float, nullable=True)

    currency = Column(String(10), default="USD")

    started_at = Column(DateTime(timezone=True), nullable=True)

    expires_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship(
        "User",
        back_populates="subscription",
    )


# ============================================================
# PAYMENT MODEL
# ============================================================

class Payment(Base):
    __tablename__ = "payments"

    id = Column(String(36), primary_key=True, default=generate_id)

    user_id = Column(
        String(36),
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    provider = Column(String(50), nullable=False)

    provider_reference = Column(String(150), nullable=False)

    amount = Column(Float, nullable=False)

    currency = Column(String(10), nullable=False)

    status = Column(
        String(30),
        default="pending",
        nullable=False,
    )

    verified_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), default=utc_now)

    __table_args__ = (
        UniqueConstraint(
            "provider",
            "provider_reference",
            name="uq_payment_provider_reference",
        ),
    )


# ============================================================
# SECURITY AUDIT LOG MODEL
# ============================================================

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=generate_id)

    user_id = Column(
        String(36),
        ForeignKey("users.id"),
        nullable=True,
        index=True,
    )

    action = Column(String(100), nullable=False)

    resource = Column(String(100), nullable=True)

    status = Column(String(30), nullable=False)

    ip_address = Column(String(50), nullable=True)

    details = Column(JSON, nullable=True)

    created_at = Column(DateTime(timezone=True), default=utc_now)


# ============================================================
# DATABASE MODEL REGISTRATION
# ============================================================

ALL_MODELS = [
    User,
    BrokerAccount,
    Trade,
    Subscription,
    Payment,
    AuditLog,
]
