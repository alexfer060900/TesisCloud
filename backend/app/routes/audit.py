from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_db
from app.models import AuditLog, User, UserRole
from app.schemas import AuditLogResponse
from app.auth import get_current_user, require_role

router = APIRouter(prefix="/api/audit", tags=["Auditoría"])


@router.get("/", response_model=list[AuditLogResponse])
async def get_audit_logs(
    page: int = 1,
    page_size: int = 50,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN)),
):
    offset = (page - 1) * page_size
    result = await db.execute(
        select(AuditLog).order_by(AuditLog.timestamp.desc()).offset(offset).limit(page_size)
    )
    return result.scalars().all()


async def log_action(
    db: AsyncSession,
    user_id: str = None,
    action: str = "read",
    resource_type: str = None,
    resource_id: str = None,
    details: dict = None,
    ip_address: str = None,
    user_agent: str = None,
):
    log = AuditLog(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.add(log)
    await db.commit()
