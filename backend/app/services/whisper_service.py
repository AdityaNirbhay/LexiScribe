import io
import logging

import numpy as np

from ..config import settings

logger = logging.getLogger(__name__)

_model = None


def load_model() -> None:
    global _model
    from faster_whisper import WhisperModel

    logger.info(
        "Loading Whisper model '%s' on %s (%s)...",
        settings.whisper_model_size,
        settings.whisper_device,
        settings.whisper_compute_type,
    )
    _model = WhisperModel(
        settings.whisper_model_size,
        device=settings.whisper_device,
        compute_type=settings.whisper_compute_type,
    )
    logger.info("Whisper model loaded.")


def get_model():
    if _model is None:
        raise RuntimeError("Whisper model not loaded")
    return _model


def decode_to_pcm(audio_bytes: bytes) -> np.ndarray:
    """Decode any audio bytes (WebM/Opus from browser, WAV, etc.) to 16 kHz mono float32 PCM."""
    import av

    buf = io.BytesIO(audio_bytes)
    container = av.open(buf)
    resampler = av.AudioResampler(format="fltp", layout="mono", rate=16000)

    frames = []
    for frame in container.decode(audio=0):
        for out in resampler.resample(frame):
            frames.append(out.to_ndarray()[0])

    for out in resampler.resample(None):
        frames.append(out.to_ndarray()[0])

    container.close()

    if not frames:
        return np.array([], dtype=np.float32)

    return np.concatenate(frames).astype(np.float32)


def transcribe_array(
    audio_array: np.ndarray,
    language: str = "en",
    initial_prompt: str | None = None,
) -> list:
    """Run Whisper on a float32 16 kHz mono array. Returns faster-whisper segments."""
    model = get_model()
    segments, _ = model.transcribe(
        audio_array,
        language=language,
        beam_size=5,
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": 300},
        initial_prompt=initial_prompt or None,
    )
    return list(segments)


def transcribe_audio_bytes(audio_bytes: bytes, language: str = "en") -> str:
    """Convenience wrapper used by non-streaming paths."""
    if not audio_bytes:
        return ""
    try:
        audio_array = decode_to_pcm(audio_bytes)
    except Exception as exc:
        logger.error("Audio decode failed: %s", exc)
        return ""
    if len(audio_array) == 0:
        return ""
    segments = transcribe_array(audio_array, language=language)
    return " ".join(seg.text.strip() for seg in segments if seg.text.strip())
