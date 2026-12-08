from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models import User, Expediente, Meeting, UserRole
from app.schemas import (
    ExpedienteCreate, ExpedienteUpdate, ExpedienteResponse,
    ExpedienteListResponse, MeetingCreate, MeetingResponse, MeetingBrief,
    PaginatedResponse,
)
from app.auth import get_current_user, require_role

router = APIRouter(prefix="/api/expedientes", tags=["Expedientes"])


@router.get("/", response_model=PaginatedResponse)
async def list_expedientes(
    page: int = Query(1, ge=1),
    page_size: int = Query(12, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    total = (await db.execute(select(func.count(Expediente.id)))).scalar_one()
    result = await db.execute(
        select(Expediente)
        .options(selectinload(Expediente.meetings), selectinload(Expediente.judge))
        .order_by(Expediente.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    expedientes = result.scalars().unique().all()
    items = [
        {
            "id": exp.id,
            "case_number": exp.case_number,
            "title": exp.title,
            "plaintiff": exp.plaintiff,
            "defendant": exp.defendant,
            "court_name": exp.court_name,
            "judge_name": exp.judge_name,
            "judge_id": exp.judge_id,
            "judge_username": exp.judge.username if exp.judge else None,
            "materia": exp.materia,
            "procedimiento": exp.procedimiento,
            "status": exp.status,
            "meetings_count": len(exp.meetings),
            "created_at": exp.created_at,
        }
        for exp in expedientes
    ]
    return {"items": items, "total": total, "page": page, "page_size": page_size}


async def _validate_judge(db: AsyncSession, judge_id):
    result = await db.execute(select(User).where(User.id == judge_id))
    judge_user = result.scalar_one_or_none()
    if not judge_user or judge_user.role != UserRole.JUDGE:
        raise HTTPException(status_code=400, detail="El usuario asignado no existe o no tiene rol de juez")
    return judge_user


@router.post("/", response_model=ExpedienteResponse, status_code=201)
async def create_expediente(
    data: ExpedienteCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.JUDGE, UserRole.SECRETARY)),
):
    existing = await db.execute(select(Expediente).where(Expediente.case_number == data.case_number))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Ya existe un expediente con ese numero de caso")

    judge_user = None
    if data.judge_id:
        judge_user = await _validate_judge(db, data.judge_id)

    expediente_data = data.model_dump()
    expediente_data["created_by"] = current_user.id
    if judge_user and not expediente_data.get("judge_name"):
        expediente_data["judge_name"] = judge_user.full_name

    expediente = Expediente(**expediente_data)
    db.add(expediente)
    await db.commit()

    result = await db.execute(
        select(Expediente).where(Expediente.id == expediente.id).options(selectinload(Expediente.meetings), selectinload(Expediente.judge))
    )
    expediente = result.scalar_one()
    return expediente


@router.get("/{expediente_id}", response_model=ExpedienteResponse)
async def get_expediente(
    expediente_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Expediente).where(Expediente.id == expediente_id).options(selectinload(Expediente.meetings), selectinload(Expediente.judge))
    )
    expediente = result.scalar_one_or_none()
    if not expediente:
        raise HTTPException(status_code=404, detail="Expediente no encontrado")
    return expediente


@router.put("/{expediente_id}", response_model=ExpedienteResponse)
async def update_expediente(
    expediente_id: str,
    data: ExpedienteUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.JUDGE, UserRole.SECRETARY)),
):
    result = await db.execute(
        select(Expediente).where(Expediente.id == expediente_id).options(selectinload(Expediente.meetings), selectinload(Expediente.judge))
    )
    expediente = result.scalar_one_or_none()
    if not expediente:
        raise HTTPException(status_code=404, detail="Expediente no encontrado")

    update_data = data.model_dump(exclude_unset=True)
    if "case_number" in update_data and update_data["case_number"] != expediente.case_number:
        existing = await db.execute(select(Expediente).where(Expediente.case_number == update_data["case_number"]))
        if existing.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Ya existe un expediente con ese numero de caso")

    if "judge_id" in update_data and update_data["judge_id"]:
        judge_user = await _validate_judge(db, update_data["judge_id"])
        if not update_data.get("judge_name"):
            update_data["judge_name"] = judge_user.full_name

    for key, value in update_data.items():
        setattr(expediente, key, value)

    await db.commit()

    result = await db.execute(
        select(Expediente).where(Expediente.id == expediente.id).options(selectinload(Expediente.meetings), selectinload(Expediente.judge))
    )
    expediente = result.scalar_one()
    return expediente


@router.delete("/{expediente_id}")
async def delete_expediente(
    expediente_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN)),
):
    result = await db.execute(select(Expediente).where(Expediente.id == expediente_id))
    expediente = result.scalar_one_or_none()
    if not expediente:
        raise HTTPException(status_code=404, detail="Expediente no encontrado")

    await db.delete(expediente)
    await db.commit()
    return {"message": "Expediente eliminado correctamente"}


@router.post("/{expediente_id}/meetings", response_model=MeetingResponse, status_code=201)
async def create_meeting_in_expediente(
    expediente_id: str,
    data: MeetingCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.JUDGE, UserRole.SECRETARY)),
):
    result = await db.execute(select(Expediente).where(Expediente.id == expediente_id))
    expediente = result.scalar_one_or_none()
    if not expediente:
        raise HTTPException(status_code=404, detail="Expediente no encontrado")

    meeting_data = data.model_dump()
    meeting_data.pop("expediente_id", None)
    meeting = Meeting(**meeting_data, expediente_id=expediente.id, created_by=current_user.id)

    if not meeting.case_number:
        meeting.case_number = expediente.case_number
    if not meeting.court_name:
        meeting.court_name = expediente.court_name
    if not meeting.judge_name:
        meeting.judge_name = expediente.judge_name

    db.add(meeting)
    await db.commit()
    await db.refresh(meeting)
    return meeting
