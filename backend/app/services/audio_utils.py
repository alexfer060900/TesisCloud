import logging
import os
import tempfile

import av

logger = logging.getLogger(__name__)

WAV_TEMP_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "audio_uploads",
    "wav_temp",
)
os.makedirs(WAV_TEMP_DIR, exist_ok=True)

TARGET_SAMPLE_RATE = 16000
TARGET_CHANNELS = 1


def convert_to_wav(input_path: str) -> str:
    if input_path.lower().endswith(".wav"):
        logger.info(f"[CONVERT] Ya es WAV, usando directamente: {input_path}")
        return input_path

    base = os.path.splitext(os.path.basename(input_path))[0]
    output_path = os.path.join(WAV_TEMP_DIR, f"{base}_converted.wav")

    logger.info(f"[CONVERT] Convirtiendo {input_path} -> WAV ({TARGET_SAMPLE_RATE}Hz mono)")

    container = av.open(input_path)
    resampler = av.audio.resampler.AudioResampler(
        format="s16",
        layout="mono",
        rate=TARGET_SAMPLE_RATE,
    )

    out_container = av.open(output_path, mode="w")
    out_stream = out_container.add_stream("pcm_s16le", rate=TARGET_SAMPLE_RATE)
    out_stream.layout = "mono"

    for frame in container.decode(audio=0):
        resampled_frames = resampler.resample(frame)
        for resampled in resampled_frames:
            for packet in out_stream.encode(resampled):
                out_container.mux(packet)

    for packet in out_stream.encode():
        out_container.mux(packet)

    out_container.close()
    container.close()

    size_mb = os.path.getsize(output_path) / (1024 * 1024)
    logger.info(f"[CONVERT] Conversion completada: {output_path} ({size_mb:.2f} MB)")

    return output_path


def cleanup_wav_temp():
    count = 0
    for f in os.listdir(WAV_TEMP_DIR):
        if f.endswith("_converted.wav"):
            os.remove(os.path.join(WAV_TEMP_DIR, f))
            count += 1
    if count > 0:
        logger.info(f"[CONVERT] Limpiados {count} archivos WAV temporales")
