"""Celery tasks for background processing of transcriptions and diarization."""

import asyncio
import json
import logging
import time
from pathlib import Path

from faster_whisper import transcribe as transcribe_whisper
import torch

from app.config import get_settings
from app.services.audio_utils import convert_to_wav, WAV_TEMP_DIR
from app.services.diarization import get_diarization_pipeline, diarize_audio
from app.services.llm_processor import generate_acta_with_gemini, MODEL_FALLBACK_ORDER
from app.database import async_session, Engine
from app.models import Meeting, AudioFile, Transcription, JudicialAct, User
from sqlalchemy import select, update

logger = logging.getLogger(__name__)
settings = get_settings()


async def transcribe_meeting_audio(meeting_id: str, audio_path: str) -> dict:
    """Background task: transcribe meeting audio and generate acta.
    
    This is designed to be run by a Celery worker.
    Returns a dict with the transcription result and acta generation status.
    """
    logger.info(f"[TASK] Iniciando transcripcion para meeting {meeting_id}, audio: {audio_path}")
    
    try:
        # Step 1: Convertir audio a WAV si no lo está
        logger.info(f"[TASK] Convirtiendo audio a WAV 16kHz mono")
        wav_path = convert_to_wav(audio_path)
        
        # Step 2: Transcribir con faster-whisper
        logger.info(f"[TASK] Iniciando transcripcion Whisper (modelo {settings.WHISPER_MODEL_SIZE})")
        model_size = settings.WHISPER_MODEL_SIZE
        
        segments, info = transcribe_whisper(
            wav_path,
            language=None,  # Auto-detect
            beam_size=5,
            vad_filter=True,
            without_timestamps=False,
        )
        
        # Step 3: Procesar segments y calcular confidence
        transcription_segments = []
        total_confidence = 0
        segment_count = 0
        
        for segment in segments:
            # confidence_score = exp(mean(avg_logprob)) - real confidence
            if segment.avg_logprob is not None:
                segment_confidence = float(f"{abs(segment.avg_logprob):.4f}")
                total_confidence += segment_confidence
                segment_count += 1
            
            transcription_segments.append({
                "start": round(segment.start, 2),
                "end": round(segment.end, 2),
                "text": segment.text.strip(),
                "language": info.language if info else "en",
                "language_probability": info.language_probs[0] if info and info.language_probs else None,
            })
        
        overall_confidence = round(total_confidence / segment_count, 2) if segment_count > 0 else "0.0"
        
        # Step 4: Diarization con pyannote
        logger.info(f"[TASK] Iniciando diarizacion pyannote")
        try:
            pipeline = get_diarization_pipeline()
            diarization = pipeline(wav_path)
            
            speakers = []
            for turn, _, speaker in diarization.itertracks(yield_label=True):
                speakers.append({
                    "start": round(turn.start, 2),
                    "end": round(turn.end, 2),
                    "speaker": speaker,
                })
        except Exception as diar_error:
            logger.warning(f"[TASK] Diarization fallo: {diar_error}")
            speakers = [{"start": s["start"], "end": s["end"], "speaker": "Desconocido"} for s in transcription_segments]
        
        # Step 5: Fusionar transcription con speakers
        logger.info(f"[TASK] Fusionando segments con speakers")
        merged = merge_transcription_with_speakers(transcription_segments, speakers)
        
        # Step 6: Generar acta con Google Gemini
        logger.info(f"[TASK] Generando acta judicial con Gemini")
        
        # Construir el contenido del acta a partir de los segments fusionados
        full_text = " ".join(seg.get("text", "") for seg in merged)
        
        # Determinar metadatos de la diligencia
        meeting_meta = {
            "marco_normativo": "Codigo Organico de la Funcion Judicial (COFJ)",
            "tipo_diligencia": "Audiencia de Juicio Oral",
            "fecha_registro": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "unidad_judicial": "Pendiente",  # Se obtendra de la BD
        }
        
        # Intentar generar acta con Gemini (con fallback automático)
        acta_result = None
        for model_name in MODEL_FALLBACK_ORDER:
            try:
                logger.info(f"[TASK] Intentando generar acta con {model_name}")
                acta_result = await generate_acta_with_gemini(
                    full_text,
                    meeting_meta,
                    model_name=model_name,
                )
                logger.info(f"[TASK] Acta generada exitosamente con {model_name}")
                break
            except Exception as e:
                logger.warning(f"[TASK] Modelo {model_name} fallo: {e}")
                continue
        
        if acta_result is None:
            logger.error(f"[TASK] Todos los modelos Gemini fallaron")
            acta_result = {
                "status": "error",
                "message": "No fue posible generar el acta con los modelos disponibles",
                "full_text": full_text,
            }
        
        # Step 7: Guardar resultados en base de datos
        async with async_session() as db:
            # Actualizar o crear el audio file
            result = await db.execute(select(AudioFile).where(AudioFile.meeting_id == meeting_id))
            audio_file = result.scalar_one_or_none()
            
            if audio_file is None:
                audio_file = AudioFile(
                    meeting_id=meeting_id,
                    original_filename=Path(audio_path).name,
                    stored_path=audio_path,
                    mime_type="audio/wav",
                )
                db.add(audio_file)
                await db.flush()
            
            # Crear o actualizar transcripción
            result = await db.execute(select(Transcription).where(Transcription.audio_file_id == audio_file.id))
            transcription = result.scalar_one_or_none()
            
            if transcription is None:
                transcription = Transcription(
                    audio_file_id=audio_file.id,
                    full_text=full_text,
                    language_detected=info.language if 'info' in dir() else "en",
                    confidence_score=str(overall_confidence),
                    whisper_model=model_size,
                    speakers=json.dumps([s.get("speaker", "Desconocido") for s in speakers]),
                    speaker_labels=json.dumps(speakers),
                    segments=json.dumps(merged),
                    processing_time_seconds=str(round(time.time() - start_time, 2)) if 'start_time' in dir() else "0",
                )
                db.add(transcription)
            else:
                # Actualizar transcription existente
                transcription.full_text = full_text
                transcription.language_detected = info.language if 'info' in dir() else "en"
                transcription.confidence_score = str(overall_confidence)
                transcription.whisper_model = model_size
                transcription.speakers = json.dumps([s.get("speaker", "Desconocido") for s in speakers])
                transcription.speaker_labels = json.dumps(speakers)
                transcription.segments = json.dumps(merged)
            
            # Generar acta judicial
            if acta_result and acta_result.get("status") != "error":
                # Crear acta judicial
                result = await db.execute(select(JudicialAct).where(JudicialAct.meeting_id == meeting_id))
                judicial_act = result.scalar_one_or_none()
                
                if judicial_act is None:
                    judicial_act = JudicialAct(
                        meeting_id=meeting_id,
                        act_type="audiencia",
                        legal_framework="COFJ",
                        content=json.dumps({
                            "marco_normativo": meeting_meta["marco_normativo"],
                            "tipo_diligencia": meeting_meta["tipo_diligencia"],
                            "fecha_registro": meeting_meta["fecha_registro"],
                            "comparecientes": [],
                            "desarrollo": {
                                "resumen_tecnico_juridico": full_text[:500] + ("..." if len(full_text) > 500 else ""),
                                "observaciones_secretariales": acta_result.get("summary", ""),
                            },
                            "resoluciones_o_acuerdos": [],
                            "acta_judicial": {
                                "marco_normativo": meeting_meta["marco_normativo"],
                                "tipo_diligencia": meeting_meta["tipo_diligencia"],
                                "fecha_registro": meeting_meta["fecha_registro"],
                                "comparecientes": [],
                                "desarrollo": {
                                    "resumen_tecnico_juridico": full_text,
                                    "observaciones_secretariales": acta_result.get("summary", ""),
                                },
                                "resoluciones_o_acuerdos": [],
                            },
                        }),
                        is_validated="false",
                        llm_model_used=acta_result.get("model_used", "gemini-3.6-flash"),
                    )
                    db.add(judicial_act)
                else:
                    # Actualizar acta existente
                    judicial_act.content = json.dumps({
                        "marco_normativo": meeting_meta["marco_normativo"],
                        "tipo_diligencia": meeting_meta["tipo_diligencia"],
                        "fecha_registro": meeting_meta["fecha_registro"],
                        "comparecientes": [],
                        "desarrollo": {
                            "resumen_tecnico_juridico": full_text,
                            "observaciones_secretariales": acta_result.get("summary", ""),
                        },
                        "resoluciones_o_acuerdos": [],
                    })
                    judicial_act.llm_model_used = acta_result.get("model_used", "gemini-3.6-flash")
                    judicial_act.raw_llm_response = acta_result.get("raw_response", "")
            
            await db.commit()
        
        logger.info(f"[TASK] Transcripcion y acta guardadas en BD para meeting {meeting_id}")
        
        return {
            "status": "completed",
            "meeting_id": meeting_id,
            "full_text": full_text,
            "confidence_score": overall_confidence,
            "speakers": [s.get("speaker", "Desconocido") for s in speakers],
            "acta_generated": acta_result is not None and acta_result.get("status") != "error",
            "acta_model": acta_result.get("model_used") if acta_result else None,
            "segments": merged,
        }
        
    except Exception as e:
        logger.error(f"[TASK] Error fatal en transcripcion para meeting {meeting_id}: {e}", exc_info=True)
        
        # Intentar guardar el error en la BD
        try:
            async with async_session() as db:
                result = await db.execute(select(AudioFile).where(AudioFile.meeting_id == meeting_id))
                audio_file = result.scalar_one_or_none()
                if audio_file:
                    result = await db.execute(select(Transcription).where(Transcription.audio_file_id == audio_file.id))
                    transcription = result.scalar_one_or_none()
                    if transcription:
                        transcription.full_text = f"ERROR: {str(e)}"
                        transcription.confidence_score = "0.0"
                        await db.commit()
        except Exception as db_error:
            logger.error(f"[TASK] Error guardando error en BD: {db_error}")
        
        return {
            "status": "error",
            "meeting_id": meeting_id,
            "error": str(e),
        }


# Punto de entrada para ejecutar la tarea de forma síncrona (para pruebas)
def run_transcription_task(meeting_id: str, audio_path: str) -> dict:
    """Executar la tarea de transcripción en el event loop actual.
    
    Útil para pruebas sin Celery.
    """
    return asyncio.run(transcribe_meeting_audio(meeting_id, audio_path))