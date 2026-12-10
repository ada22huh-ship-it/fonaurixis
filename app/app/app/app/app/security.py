
"""
FONAURIXIS MEGALODON
FALCON MASTER EDITION

Security utilities:
- Password hashing and verification
- Broker credential encryption
- Access token creation and verification
"""

import os
import logging
import secrets

from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt

from cryptography.fernet import Fernet, InvalidToken
from pwdlib import PasswordHash


logger = logging.getLogger(__name__)

# ============================================================
# PASSWORD SECURITY
# ============================================================

password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Securely hash a user's password."""

    if not password or len(password) < 12:
        raise ValueError(
            "Password must contain at least 12 characters."
        )

    return password_hasher.hash(password)


def verify_password(
    password: str,
    password_hash: str,
) -> bool:
    """Verify a password against its stored hash."""

    if not password or not password_hash:
        return False

    try:
        return password_hasher.verify(
            password,
            password_hash,
        )
    except Exception:
        logger.warning("Password verification failed.")
        return False


# ============================================================
# CREDENTIAL ENCRYPTION
# ============================================================

def get_fernet() -> Fernet:
    """
    Load the persistent Fernet encryption key.

    The same key must be retained across application restarts.
    Never generate a new key automatically in production.
    """

    key = os.getenv("ENCRYPTION_KEY", "").strip()

    if not key:
        raise RuntimeError(
            "ENCRYPTION_KEY is missing. "
            "Configure it before encrypting credentials."
        )

    try:
        return Fernet(key.encode("utf-8"))

    except Exception as exc:
        raise RuntimeError(
            "ENCRYPTION_KEY is invalid. "
            "Provide a valid Fernet key."
        ) from exc


def encrypt_secret(value: str) -> str:
    """Encrypt a broker token or other sensitive value."""

    if not value:
        raise ValueError("Cannot encrypt an empty value.")

    encrypted = get_fernet().encrypt(
        value.encode("utf-8")
    )

    return encrypted.decode("utf-8")


def decrypt_secret(encrypted_value: str) -> str:
    """Decrypt a previously encrypted credential."""

    if not encrypted_value:
        raise ValueError("Encrypted value is empty.")

    try:
        decrypted = get_fernet().decrypt(
            encrypted_value.encode("utf-8")
        )

        return decrypted.decode("utf-8")

    except InvalidToken as exc:
        logger.error("Credential decryption failed.")
        raise ValueError(
            "Credential cannot be decrypted."
        ) from exc


# ============================================================
# ACCESS TOKEN SECURITY
# ============================================================

JWT_ALGORITHM = "HS256"

ACCESS_TOKEN_MINUTES = 30


def get_jwt_secret() -> str:
    """Load the persistent signing secret."""

    secret = os.getenv("SECRET_KEY", "").strip()

    if not secret:
        raise RuntimeError(
            "SECRET_KEY is not configured."
        )

    if secret == "development-only-change-this":
        if os.getenv("ENVIRONMENT", "development").lower() == "production":
            raise RuntimeError(
                "The default development secret is forbidden in production."
            )

    if len(secret) < 32:
        raise RuntimeError(
            "SECRET_KEY must contain at least 32 characters."
        )

    return secret


def create_access_token(
    user_id: str,
    expires_minutes: int = ACCESS_TOKEN_MINUTES,
) -> str:
    """Create a signed access token for an authenticated user."""

    if not user_id:
        raise ValueError("User ID is required.")

    if expires_minutes <= 0:
        raise ValueError("Token lifetime must be positive.")

    now = datetime.now(timezone.utc)

    payload = {
        "sub": user_id,
        "iat": now,
        "exp": now + timedelta(minutes=expires_minutes),
        "jti": secrets.token_urlsafe(16),
        "type": "access",
    }

    return jwt.encode(
        payload,
        get_jwt_secret(),
        algorithm=JWT_ALGORITHM,
    )


def verify_access_token(token: str) -> Optional[str]:
    """
    Verify an access token.

    Returns the user ID if valid, otherwise None.
    """

    if not token:
        return None

    try:
        payload = jwt.decode(
            token,
            get_jwt_secret(),
            algorithms=[JWT_ALGORITHM],
            options={
                "require": ["sub", "iat", "exp", "jti", "type"]
            },
        )

        if payload.get("type") != "access":
            return None

        return payload.get("sub")

    except jwt.InvalidTokenError:
        return None

    except RuntimeError:
        logger.exception("Token verification configuration error.")
        raise


# ============================================================
# RANDOM SECURITY TOKENS
# ============================================================

def generate_secure_token(length: int = 32) -> str:
    """Generate a cryptographically secure random token."""

    if length < 16 or length > 128:
        raise ValueError(
            "Token length must be between 16 and 128."
        )

    return secrets.token_urlsafe(length)


# ============================================================
# SECURITY MODULE STATUS
# ============================================================

def security_configuration_status() -> dict:
    """Report whether required security secrets are configured."""

    return {
        "encryption_key_configured": bool(
            os.getenv("ENCRYPTION_KEY")
        ),
        "jwt_secret_configured": bool(
            os.getenv("SECRET_KEY")
        ),
        "password_hashing_available": True,
        "credential_encryption_available": bool(
            os.getenv("ENCRYPTION_KEY")
        ),
    }
