from sqlalchemy.orm import Session
from app.models.db_models import AuditLog


def record_audit(
    db: Session,
    action: str,
    resource: str = "",
    username: str = "system",
    user_id: int | None = None,
    details: dict | None = None,
) -> AuditLog:
    entry = AuditLog(
        user_id=user_id,
        username=username,
        action=action,
        resource=resource,
        details=details or {},
        read_only_enforced=True,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry
