
import json
import os
from typing import Any

from cryptography.fernet import Fernet, InvalidToken
from dotenv import load_dotenv


load_dotenv()


class CredentialEncryptionError(Exception):
    """Raised when credential encryption or decryption fails."""


def get_fernet() -> Fernet:
    """
    Load the persistent encryption key.

    Set ENCRYPTION_KEY in the deployment environment.
    Never generate a new key automatically in production.
    """

    key = os.getenv("ENCRYPTION_KEY")

    if not key:
        raise CredentialEncryptionError(
            "ENCRYPTION_KEY is missing from the environment."
        )

    try:
        return Fernet(key.encode("utf-8"))
    except Exception as exc:
        raise CredentialEncryptionError(
            "ENCRYPTION_KEY is invalid. Generate a valid Fernet key."
        ) from exc


def encrypt_credentials(credentials: dict[str, Any]) -> str:
    """Encrypt a broker credential dictionary."""

    if not isinstance(credentials, dict) or not credentials:
        raise CredentialEncryptionError(
            "Credentials must be a non-empty dictionary."
        )

    try:
        serialized = json.dumps(
            credentials,
            separators=(",", ":"),
        ).encode("utf-8")

        encrypted = get_fernet().encrypt(serialized)

        return encrypted.decode("utf-8")

    except CredentialEncryptionError:
        raise
    except Exception as exc:
        raise CredentialEncryptionError(
            "Unable to encrypt broker credentials."
        ) from exc


def decrypt_credentials(encrypted_value: str) -> dict[str, Any]:
    """Decrypt stored broker credentials."""

    if not encrypted_value:
        raise CredentialEncryptionError(
            "Encrypted credentials are missing."
        )

    try:
        decrypted = get_fernet().decrypt(
            encrypted_value.encode("utf-8")
        )

        credentials = json.loads(decrypted.decode("utf-8"))

        if not isinstance(credentials, dict):
            raise CredentialEncryptionError(
                "Decrypted credential data has an invalid format."
            )

        return credentials

    except InvalidToken as exc:
        raise CredentialEncryptionError(
            "Credentials could not be decrypted. "
            "Check that the original encryption key is being used."
        ) from exc

    except CredentialEncryptionError:
        raise
    except Exception as exc:
        raise CredentialEncryptionError(
            "Unable to decrypt broker credentials."
        ) from exc
