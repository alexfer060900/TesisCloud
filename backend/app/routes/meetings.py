import asyncio
import logging
import os
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models import User, Meeting, AudioFile, Transcription, Expediente, UserRole
from app.schemas import MeetingCreate, MeetingResponse, AudioFileResponse, TranscriptionResponse, PaginatedResponse
from app.auth import get_current_user, require_role
from app.services.transcription import transcribe_audio
from app.services.diarization import diarize_audio, merge_transcription_with_speakers
from app.services.storage import get_s3_client, get_bucket_name, ensure_bucket_exists
from app.config import get_settings

logger = logging.getLogger(__name__)

settings = get_settings()

router = APIRouter(prefix="/api/meetings", tags=["Reuniones"])

s3_client = get_s3_client()
BUCKET_NAME = get_bucket_name()


@router.post("/", response_model=MeetingResponse, status_code=201)
async def create_meeting(
    data: MeetingCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.JUDGE, UserRole.SECRETARY)),
):
    meeting_data = data.model_dump()
    expediente_id = meeting_data.pop("expediente_id", None)

    if not expediente_id:
        raise HTTPException(
            status_code=400,
            detail="Las audiencias deben crearse dentro de un expediente. Use POST /api/expedientes/{id}/meetings",
        )

    meeting = Meeting(**meeting_data, created_by=current_user.id)

    result = await db.execute(select(Expediente).where(Expediente.id == expediente_id))
    expediente = result.scalar_one_or_none()
    if not expediente:
        raise HTTPException(status_code=404, detail="Expediente no encontrado")
    meeting.expediente_id = expediente.id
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


@router.get("/", response_model=PaginatedResponse)
async def list_meetings(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    total = (await db.execute(select(func.count(Meeting.id)))).scalar_one()
    result = await db.execute(
        select(Meeting)
        .order_by(Meeting.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    meetings = result.scalars().all()
    return {
        "items": [MeetingResponse.model_validate(m).model_dump(mode="json") for m in meetings],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/{meeting_id}", response_model=MeetingResponse)
async def get_meeting(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Meeting).where(Meeting.id == meeting_id))
    meeting = result.scalar_one_or_none()
    if not meeting:
        raise HTTPException(status_code=404, detail="Reunión no encontrada")
    return meeting


@router.post("/{meeting_id}/upload-audio", response_model=AudioFileResponse)
async def upload_audio(
    meeting_id: str,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.JUDGE, UserRole.SECRETARY)),
):
    from io import BytesIO

    result = await db.execute(select(Meeting).where(Meeting.id == meeting_id))
    meeting = result.scalar_one_or_none()
    if not meeting:
        raise HTTPException(status_code=404, detail="Reunión no encontrada")

    ensure_bucket_exists()

    file_id = uuid.uuid4()
    ext = os.path.splitext(file.filename)[1]
    stored_filename = f"{file_id}{ext}"
    s3_key = f"audios/{stored_filename}"

    content = await file.read()

    try:
        s3_client.upload_fileobj(
            BytesIO(content),
            BUCKET_NAME,
            s3_key,
            ExtraArgs={"ContentType": file.content_type or "audio/wav"},
        )
    except Exception as e:
        logger.error(f"[STORAGE] Error subiendo a MinIO: {e}")
        raise HTTPException(status_code=500, detail=f"Error al subir audio a storage: {str(e)}")

    file_size_bytes = str(len(content))

    audio = AudioFile(
        meeting_id=meeting.id,
        original_filename=file.filename,
        stored_path=s3_key,
        file_size_bytes=file_size_bytes,
        mime_type=file.content_type,
    )
    db.add(audio)
    await db.commit()
    await db.refresh(audio)
    return audio


@router.post("/{meeting_id}/transcribe", response_model=TranscriptionResponse)
async def transcribe_meeting_audio(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.JUDGE, UserRole.SECRETARY)),
):
    try:
        result = await db.execute(
            select(AudioFile).where(AudioFile.meeting_id == meeting_id).options(selectinload(AudioFile.transcription))
        )
        audio = result.scalars().first()
        if not audio:
            raise HTTPException(status_code=404, detail="No hay audio para esta reunión")

        if audio.transcription:
            logger.info(f"[TRANSCRIBE] Transcripcion ya existe para meeting {meeting_id}, retornando existente")
            return audio.transcription

        logger.info(f"[TRANSCRIBE] Iniciando transcripcion para meeting {meeting_id}, archivo: {audio.original_filename}")

        tx_data = await asyncio.to_thread(transcribe_audio, audio.stored_path)
        logger.info(
            f"[TRANSCRIBE] Whisper completado | "
            f"Idioma: {tx_data['language_detected']} | "
            f"Segments: {len(tx_data['segments'])} | "
            f"Tiempo: {tx_data['processing_time_seconds']}s"
        )

        try:
            speaker_segments = await asyncio.to_thread(diarize_audio, audio.stored_path)
            tx_data["segments"] = merge_transcription_with_speakers(tx_data["segments"], speaker_segments)

            seen = set()
            ordered_speakers = []
            for s in speaker_segments:
                if s["speaker"] not in seen:
                    seen.add(s["speaker"])
                    ordered_speakers.append(s["speaker"])
            ordered_speakers.sort(key=lambda spk: int(spk.split("_")[-1]) if spk.startswith("SPEAKER_") else 0)
            tx_data["speakers"] = ordered_speakers
            logger.info(
                f"[TRANSCRIBE] Diarizacion completada | "
                f"Speakers detectados: {tx_data['speakers']} | "
                f"Segments finales (post-merge): {len(tx_data['segments'])}"
            )
        except Exception as e:
            logger.error(f"[TRANSCRIBE] Diarizacion FALLÓ: {type(e).__name__}: {str(e)}", exc_info=True)
            tx_data["speakers"] = []
            for seg in tx_data["segments"]:
                seg["speaker"] = "Desconocido"

        transcription = Transcription(
            audio_file_id=audio.id,
            full_text=tx_data["full_text"],
            language_detected=tx_data["language_detected"],
            confidence_score=str(tx_data["confidence_score"]) if tx_data["confidence_score"] else None,
            language_probability=str(tx_data["language_probability"]) if tx_data.get("language_probability") else None,
            speakers=tx_data.get("speakers"),
            segments=tx_data["segments"],
            processing_time_seconds=tx_data["processing_time_seconds"],
            whisper_model=tx_data["whisper_model"],
        )
        db.add(transcription)
        await db.commit()
        await db.refresh(transcription)

        logger.info(f"[TRANSCRIBE] Transcripcion guardada en BD | ID: {transcription.id}")
        return transcription
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[TRANSCRIBE] Error fatal: {type(e).__name__}: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{meeting_id}/transcription", response_model=TranscriptionResponse)
async def get_transcription(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(AudioFile).where(AudioFile.meeting_id == meeting_id).options(selectinload(AudioFile.transcription))
    )
    audio = result.scalars().first()
    if not audio or not audio.transcription:
        raise HTTPException(status_code=404, detail="No hay transcripción disponible")
    return audio.transcription


@router.get("/{meeting_id}/audio")
async def get_audio(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(AudioFile).where(AudioFile.meeting_id == meeting_id).options(selectinload(AudioFile.transcription))
    )
    audio = result.scalars().first()
    if not audio:
        raise HTTPException(status_code=404, detail="No hay audio para esta reunión")

    # Generar presigned URL de MinIO para acceso directo al archivo
    try:
        presigned_url = s3_client.generate_presigned_url(
            'get_object',
            Params={'Bucket': BUCKET_NAME, 'Key': audio.stored_path},
            ExpiresIn=3600  # URL válida por 1 hora
        )
    except Exception as e:
        logger.error(f"[STORAGE] Error generando presigned URL: {e}")
        presigned_url = None

    return {
        "id": str(audio.id),
        "original_filename": audio.original_filename,
        "file_size_bytes": int(audio.file_size_bytes) if audio.file_size_bytes else None,
        "duration_seconds": float(audio.duration_seconds) if audio.duration_seconds else None,
        "mime_type": audio.mime_type,
        "uploaded_at": audio.uploaded_at.isoformat() if audio.uploaded_at else None,
        "s3_key": audio.stored_path,
        "minio_url": presigned_url,
        "transcription": {
            "id": str(audio.transcription.id),
            "full_text": audio.transcription.full_text,
            "language_detected": audio.transcription.language_detected,
            "whisper_model": audio.transcription.whisper_model,
            "speakers": audio.transcription.speakers,
            "speaker_labels": audio.transcription.speaker_labels,
            "segments": audio.transcription.segments,
            "confidence_score": audio.transcription.confidence_score,
            "language_probability": audio.transcription.language_probability,
            "processing_time_seconds": audio.transcription.processing_time_seconds,
        } if audio.transcription else None,
    }


@router.put("/{meeting_id}/speaker-labels")
async def update_speaker_labels(
    meeting_id: str,
    labels: dict,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.JUDGE, UserRole.SECRETARY)),
):
    result = await db.execute(
        select(AudioFile).where(AudioFile.meeting_id == meeting_id).options(selectinload(AudioFile.transcription))
    )
    audio = result.scalars().first()
    if not audio or not audio.transcription:
        raise HTTPException(status_code=404, detail="No hay transcripción para esta reunión")

    audio.transcription.speaker_labels = labels
    db.add(audio.transcription)
    await db.commit()
    await db.refresh(audio.transcription)

    return {"message": "Etiquetas de hablantes actualizadas", "speaker_labels": labels}
