import logging
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models import User, Meeting, Transcription, AudioFile, JudicialAct, UserRole, AuditAction
from app.schemas import JudicialActCreate, JudicialActUpdate, JudicialActResponse
from app.auth import get_current_user, require_role
from app.routes.audit import log_action
from app.services.llm_processor import process_transcription_to_acta
from app.services.pdf_generator import generate_acta_pdf

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/acts", tags=["Actas Judiciales"])


@router.post("/generate", response_model=JudicialActResponse, status_code=201)
async def generate_judicial_act(
    data: JudicialActCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.JUDGE, UserRole.SECRETARY)),
):
    try:
        logger.info(f"Generating act for meeting_id={data.meeting_id}, user={current_user.username}")
        
        result = await db.execute(
            select(Meeting).where(Meeting.id == data.meeting_id)
        )
        meeting = result.scalar_one_or_none()
        if not meeting:
            raise HTTPException(status_code=404, detail="Reunión no encontrada")

        audio_result = await db.execute(
            select(AudioFile).options(selectinload(AudioFile.transcription)).where(AudioFile.meeting_id == meeting.id)
        )
        audio = audio_result.scalars().first()
        if not audio or not audio.transcription:
            raise HTTPException(status_code=400, detail="Primero debes transcribir el audio de esta reunión")

        transcription = audio.transcription

        meeting_info = {
            "case_number": meeting.case_number,
            "court_name": meeting.court_name,
            "judge_name": meeting.judge_name,
            "title": meeting.title,
        }

        logger.info(f"Calling LLM for transcription_id={transcription.id}")
        llm_result = await process_transcription_to_acta(
            transcription_text=transcription.full_text,
            meeting_info=meeting_info,
        )

        content = llm_result["content"]
        act_type = "Acta Judicial"
        legal_framework = "Código Orgánico de la Función Judicial (COFJ)"

        if "acta_judicial" in content:
            act_type = content["acta_judicial"].get("tipo_diligencia", act_type)
            legal_framework = content["acta_judicial"].get("marco_normativo", legal_framework)

        act = JudicialAct(
            meeting_id=meeting.id,
            act_type=act_type,
            legal_framework=legal_framework,
            content=content,
            raw_llm_response=llm_result["raw_response"],
            llm_model_used=llm_result["llm_model_used"],
        )
        db.add(act)
        await db.commit()
        await db.refresh(act)

        await log_action(
            db=db,
            user_id=str(current_user.id),
            action=AuditAction.GENERATE_ACTA,
            resource_type="judicial_act",
            resource_id=str(act.id),
            details={"meeting_id": str(meeting.id), "model_used": llm_result["llm_model_used"]},
        )

        logger.info(f"Act generated successfully: act_id={act.id}")
        return act
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating act: {type(e).__name__}: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error al generar acta: {str(e)}")


@router.get("/meeting/{meeting_id}", response_model=list[JudicialActResponse])
async def get_acts_by_meeting(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(JudicialAct)
        .where(JudicialAct.meeting_id == meeting_id)
        .options(selectinload(JudicialAct.validated_by_user))
        .order_by(JudicialAct.created_at.desc())
    )
    return result.scalars().all()


@router.get("/{act_id}", response_model=JudicialActResponse)
async def get_act(
    act_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(JudicialAct)
        .where(JudicialAct.id == act_id)
        .options(selectinload(JudicialAct.validated_by_user))
    )
    act = result.scalar_one_or_none()
    if not act:
        raise HTTPException(status_code=404, detail="Acta no encontrada")
    return act


async def _get_act_with_validator(db: AsyncSession, act_id: str):
    result = await db.execute(
        select(JudicialAct)
        .where(JudicialAct.id == act_id)
        .options(selectinload(JudicialAct.validated_by_user))
        .execution_options(populate_existing=True)
    )
    return result.scalar_one_or_none()


@router.put("/{act_id}/validate", response_model=JudicialActResponse)
async def validate_act(
    act_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.JUDGE, UserRole.SECRETARY)),
):
    act = await _get_act_with_validator(db, act_id)
    if not act:
        raise HTTPException(status_code=404, detail="Acta no encontrada")

    if act.is_validated == "true":
        raise HTTPException(status_code=409, detail="El acta ya esta validada")

    act.is_validated = "true"
    act.validated_by = current_user.id
    await db.commit()

    act = await _get_act_with_validator(db, act_id)

    await log_action(
        db=db,
        user_id=str(current_user.id),
        action=AuditAction.UPDATE,
        resource_type="judicial_act",
        resource_id=str(act.id),
        details={"validation": "validated", "meeting_id": str(act.meeting_id)},
    )
    return act


@router.put("/{act_id}/revert-validation", response_model=JudicialActResponse)
async def revert_act_validation(
    act_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.JUDGE, UserRole.SECRETARY)),
):
    act = await _get_act_with_validator(db, act_id)
    if not act:
        raise HTTPException(status_code=404, detail="Acta no encontrada")

    if act.is_validated != "true":
        raise HTTPException(status_code=409, detail="El acta no esta validada")

    act.is_validated = "false"
    act.validated_by = None
    await db.commit()

    act = await _get_act_with_validator(db, act_id)

    await log_action(
        db=db,
        user_id=str(current_user.id),
        action=AuditAction.UPDATE,
        resource_type="judicial_act",
        resource_id=str(act.id),
        details={"validation": "reverted", "meeting_id": str(act.meeting_id)},
    )
    return act


@router.put("/{act_id}", response_model=JudicialActResponse)
async def update_act(
    act_id: str,
    data: JudicialActUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.JUDGE, UserRole.SECRETARY)),
):
    result = await db.execute(select(JudicialAct).where(JudicialAct.id == act_id))
    act = result.scalar_one_or_none()
    if not act:
        raise HTTPException(status_code=404, detail="Acta no encontrada")

    if act.is_validated == "true":
        raise HTTPException(
            status_code=409,
            detail="El acta esta VALIDADA y no puede editarse. Un juez o secretario debe revertir la validacion primero",
        )

    act.content = data.content

    if "acta_judicial" in data.content:
        act.act_type = data.content["acta_judicial"].get("tipo_diligencia", act.act_type)
        act.legal_framework = data.content["acta_judicial"].get("marco_normativo", act.legal_framework)

    await db.commit()

    act = await _get_act_with_validator(db, act_id)

    await log_action(
        db=db,
        user_id=str(current_user.id),
        action=AuditAction.UPDATE,
        resource_type="judicial_act",
        resource_id=str(act.id),
        details={"meeting_id": str(act.meeting_id)},
    )

    return act


@router.get("/{act_id}/export-pdf")
async def export_act_pdf(
    act_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(JudicialAct)
        .where(JudicialAct.id == act_id)
        .options(selectinload(JudicialAct.validated_by_user))
    )
    act = result.scalar_one_or_none()
    if not act:
        raise HTTPException(status_code=404, detail="Acta no encontrada")

    meeting_result = await db.execute(
        select(Meeting).where(Meeting.id == act.meeting_id)
    )
    meeting = meeting_result.scalar_one_or_none()

    meeting_info = {}
    if meeting:
        meeting_info = {
            "case_number": meeting.case_number,
            "court_name": meeting.court_name,
            "judge_name": meeting.judge_name,
            "title": meeting.title,
        }

    try:
        pdf_bytes = generate_acta_pdf(
            act.content,
            meeting_info,
            is_validated=(act.is_validated == "true"),
            validated_by_name=act.validated_by_user.username if act.validated_by_user else None,
        )
    except Exception as e:
        logger.error(f"Error generating PDF: {type(e).__name__}: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error al generar PDF: {str(e)}")

    await log_action(
        db=db,
        user_id=str(current_user.id),
        action=AuditAction.EXPORT,
        resource_type="judicial_act",
        resource_id=str(act.id),
        details={"format": "pdf", "meeting_id": str(act.meeting_id)},
    )

    filename = f"acta_{meeting.case_number or act.id}.pdf" if meeting else f"acta_{act.id}.pdf"
    logger.info(f"PDF export: act_id={act.id}, pdf_bytes_size={len(pdf_bytes)}, first_bytes={pdf_bytes[:20]}")
    return StreamingResponse(
        iter([pdf_bytes]),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
            "Expires": "0",
        },
    )
