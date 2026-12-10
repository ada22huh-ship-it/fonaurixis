
import json
import logging
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.models import AuditLog


logger = logging.getLogger(__name__)


def write_audit_log(
    db: Session,
    action: str,
    user_id: Optional[int] = None,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    details: Optional[dict[str, Any]] = None,
    success: bool = True,
) -> AuditLog:
    """
    Store an application audit event in the database.

    Never include passwords, API tokens, encryption keys,
    payment secrets, or full authentication headers in details.
    """

    safe_details = details or {}

    record = AuditLog(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=json.dumps(
            safe_details,
            default=str,
            separators=(",", ":"),
        ),
        success=success,
        created_at=datetime.now(timezone.utc),
    )

    try:
        db.add(record)
        db.commit()
        db.refresh(record)

        return record

    except Exception:
        db.rollback()
        logger.exception("Unable to write audit log.")
        raise
