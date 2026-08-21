import logging
import math
import time
from faster_whisper import WhisperModel
from app.config import get_settings
from app.services.audio_utils import convert_to_wav

logger = logging.getLogger(__name__)

settings = get_settings()

_model = None


def get_whisper_model() -> WhisperModel:
    global _model
    if _model is None:
        _model = WhisperModel(
            settings.WHISPER_MODEL_SIZE,
            device=settings.WHISPER_DEVICE,
            compute_type=settings.WHISPER_COMPUTE_TYPE,
        )
    return _model


def transcribe_audio(audio_path: str) -> dict:
    start = time.time()

    wav_path = convert_to_wav(audio_path)
    logger.info(f"[TRANSCRIBE] Usando WAV para Whisper: {wav_path}")

    model = get_whisper_model()

    segments_iter, info = model.transcribe(
        wav_path,
        beam_size=5,
        language=None,
        vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=500),
    )

    segments = []
    full_text_parts = []
    log_probs = []
    for segment in segments_iter:
        seg_data = {
            "start": round(segment.start, 2),
            "end": round(segment.end, 2),
            "text": segment.text.strip(),
            "avg_logprob": round(segment.avg_logprob, 4) if segment.avg_logprob is not None else None,
            "no_speech_prob": round(segment.no_speech_prob, 4) if segment.no_speech_prob is not None else None,
            "compression_ratio": round(segment.compression_ratio, 4) if segment.compression_ratio is not None else None,
        }
        segments.append(seg_data)
        full_text_parts.append(segment.text.strip())
        if segment.avg_logprob is not None:
            log_probs.append(segment.avg_logprob)

    elapsed = round(time.time() - start, 2)

    if log_probs:
        mean_logprob = sum(log_probs) / len(log_probs)
        confidence_score = round(math.exp(mean_logprob), 4)
    else:
        confidence_score = None

    logger.info(
        f"[TRANSCRIBE] Confidence calculado | "
        f"mean_logprob={mean_logprob if log_probs else 'N/A'} | "
        f"confidence_score={confidence_score} | "
        f"language_probability={round(info.language_probability, 4) if info.language_probability else 'N/A'}"
    )

    return {
        "full_text": " ".join(full_text_parts),
        "language_detected": info.language,
        "confidence_score": confidence_score,
        "language_probability": round(info.language_probability, 4) if info.language_probability else None,
        "segments": segments,
        "processing_time_seconds": str(elapsed),
        "whisper_model": settings.WHISPER_MODEL_SIZE,
    }
