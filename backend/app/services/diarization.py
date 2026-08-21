import logging
import time
from app.config import get_settings
from app.services.audio_utils import convert_to_wav

logger = logging.getLogger(__name__)
settings = get_settings()

_pipeline = None


def get_diarization_pipeline():
    from pyannote.audio import Pipeline

    global _pipeline
    if _pipeline is None:
        logger.info("Cargando pipeline de diarizacion pyannote/speaker-diarization-3.1...")
        _pipeline = Pipeline.from_pretrained(
            "pyannote/speaker-diarization-3.1",
            use_auth_token=settings.HUGGINGFACE_TOKEN,
        )
        logger.info("Pipeline de diarizacion cargado correctamente")
    return _pipeline


def diarize_audio(audio_path: str) -> list[dict]:
    start = time.time()
    logger.info(f"[DIARIZACION] Iniciando diarizacion para: {audio_path}")

    wav_path = convert_to_wav(audio_path)
    logger.info(f"[DIARIZACION] Usando WAV para pyannote: {wav_path}")

    pipeline = get_diarization_pipeline()
    diarization = pipeline(wav_path)

    speakers = []
    for turn, _, speaker in diarization.itertracks(yield_label=True):
        speakers.append({
            "start": round(turn.start, 2),
            "end": round(turn.end, 2),
            "speaker": speaker,
        })

    elapsed = round(time.time() - start, 2)
    seen = set()
    unique_speakers = []
    for s in speakers:
        if s["speaker"] not in seen:
            seen.add(s["speaker"])
            unique_speakers.append(s["speaker"])
    logger.info(
        f"[DIARIZACION] Completada en {elapsed}s | "
        f"Segmentos de speakers: {len(speakers)} | "
        f"Speakers unicos: {unique_speakers} | "
        f"Rango tiempo: {speakers[0]['start'] if speakers else 0}s - {speakers[-1]['end'] if speakers else 0}s"
    )

    return speakers


def merge_transcription_with_speakers(transcription_segments: list[dict], speaker_segments: list[dict]) -> list[dict]:
    logger.info(
        f"[MERGE] Iniciando merge | "
        f"Segments de Whisper: {len(transcription_segments)} | "
        f"Segments de speakers: {len(speaker_segments)}"
    )

    if not transcription_segments:
        logger.warning("[MERGE] No hay segments de Whisper para merge")
        return []

    if not speaker_segments:
        logger.warning("[MERGE] No hay segments de speakers - todos quedan como Desconocido")
        return [{"speaker": "Desconocido", **seg} for seg in transcription_segments]

    assigned = []
    unassigned_count = 0

    for seg in transcription_segments:
        seg_start = seg["start"]
        seg_end = seg["end"]

        best_speaker = "Desconocido"
        best_overlap = 0

        for spk in speaker_segments:
            overlap_start = max(seg_start, spk["start"])
            overlap_end = min(seg_end, spk["end"])
            overlap = max(0, overlap_end - overlap_start)

            if overlap > best_overlap:
                best_overlap = overlap
                best_speaker = spk["speaker"]

        if best_speaker == "Desconocido":
            unassigned_count += 1

        assigned.append({
            "speaker": best_speaker,
            "start": seg_start,
            "end": seg_end,
            "text": seg["text"],
        })

    logger.info(
        f"[MERGE] Asignacion completada | "
        f"Asignados correctamente: {len(assigned) - unassigned_count} | "
        f"Sin asignar (Desconocido): {unassigned_count}"
    )

    merged = []
    for seg in assigned:
        if merged and merged[-1]["speaker"] == seg["speaker"]:
            merged[-1]["text"] += " " + seg["text"]
            merged[-1]["end"] = seg["end"]
        else:
            merged.append({
                "speaker": seg["speaker"],
                "start": seg["start"],
                "end": seg["end"],
                "text": seg["text"],
            })

    seen = set()
    unique_speakers_after = []
    for s in merged:
        if s["speaker"] not in seen:
            seen.add(s["speaker"])
            unique_speakers_after.append(s["speaker"])
    logger.info(
        f"[MERGE] Bloques finales: {len(merged)} | "
        f"Speakers unicos en resultado: {unique_speakers_after}"
    )

    return merged
