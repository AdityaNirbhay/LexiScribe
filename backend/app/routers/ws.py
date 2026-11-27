import asyncio
import logging
import time

import numpy as np
from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect
from jose import JWTError

from ..config import settings
from ..security import decode_token
from ..services.whisper_service import decode_to_pcm, transcribe_array

logger = logging.getLogger(__name__)

router = APIRouter()

SAMPLE_RATE = 16_000
WINDOW_SEC = 8.0        # Whisper always sees at most this much audio — constant cost
OVERLAP_SEC = 1.0       # overlap with previous window to avoid cutting mid-word


@router.websocket("/ws/transcribe")
async def websocket_transcribe(
    websocket: WebSocket,
    token: str = Query(...),
):
    try:
        payload = decode_token(token)
        user_id = payload.get("sub")
        if not user_id:
            await websocket.close(code=4001)
            return
    except JWTError:
        await websocket.close(code=4001)
        return

    await websocket.accept()
    logger.info("WebSocket opened for user %s", user_id)

    # Raw WebM bytes — needed to decode PCM (WebM header is in the first chunk only,
    # so we must keep the full stream to decode it correctly with PyAV).
    full_audio: list[bytes] = []

    # Running PCM cache — we decode the full WebM once per flush but only keep
    # what we need; for long recordings this is cheaper than re-decoding.
    full_pcm: np.ndarray = np.array([], dtype=np.float32)

    # Text we have already finalized (audio before the current window).
    finalized_text: str = ""
    # Sample index up to which we have finalized text.
    finalized_up_to_sample: int = 0

    last_flush = time.monotonic()
    loop = asyncio.get_event_loop()

    def _process_audio() -> str | None:
        """CPU-bound: decode new audio, run Whisper on the sliding window."""
        nonlocal full_pcm, finalized_text, finalized_up_to_sample

        raw = b"".join(full_audio)
        try:
            full_pcm = decode_to_pcm(raw)
        except Exception as exc:
            logger.error("PCM decode error: %s", exc)
            return None

        total_samples = len(full_pcm)
        if total_samples == 0:
            return None

        # Window: start from (finalized_up_to_sample - overlap) so we don't
        # cut a word at the boundary, capped to WINDOW_SEC of audio.
        overlap_samples = int(OVERLAP_SEC * SAMPLE_RATE)
        window_start = max(0, finalized_up_to_sample - overlap_samples)
        window_end = total_samples
        window_pcm = full_pcm[window_start:window_end]

        # Keep window at most WINDOW_SEC long — constant cost regardless of recording length.
        max_window = int(WINDOW_SEC * SAMPLE_RATE)
        if len(window_pcm) > max_window:
            window_pcm = window_pcm[-max_window:]
            window_start = window_end - max_window

        window_start_sec = window_start / SAMPLE_RATE

        segments = transcribe_array(window_pcm, initial_prompt=finalized_text or None)
        if not segments:
            return finalized_text if finalized_text else None

        # Collect only segments that start after the finalized boundary.
        finalized_sec = finalized_up_to_sample / SAMPLE_RATE
        new_parts: list[str] = []
        new_end_sample = finalized_up_to_sample

        for seg in segments:
            abs_start_sec = window_start_sec + seg.start
            abs_end_sec = window_start_sec + seg.end
            # Accept segment if it starts at or after finalized point (minus small tolerance).
            if abs_start_sec >= finalized_sec - 0.3 and seg.text.strip():
                new_parts.append(seg.text.strip())
                new_end_sample = max(new_end_sample, int(abs_end_sec * SAMPLE_RATE))

        if new_parts:
            new_text = " ".join(new_parts)
            # Finalize text up to the last processed segment so we don't re-transcribe it.
            # Only finalize when the window is full (i.e. more audio is coming after).
            if len(window_pcm) >= max_window * 0.9:
                finalized_text = (finalized_text + " " + new_text).strip()
                finalized_up_to_sample = new_end_sample
                return finalized_text
            else:
                # Window is still growing — return current state without finalizing.
                return (finalized_text + " " + new_text).strip() if finalized_text else new_text

        return finalized_text if finalized_text else None

    try:
        while True:
            try:
                data = await asyncio.wait_for(
                    websocket.receive_bytes(), timeout=30.0
                )
            except asyncio.TimeoutError:
                await websocket.send_json({"type": "timeout"})
                await websocket.close()
                return

            if data:
                full_audio.append(data)

            elapsed = time.monotonic() - last_flush
            if elapsed >= settings.chunk_accumulate_seconds and full_audio:
                last_flush = time.monotonic()

                text = await loop.run_in_executor(None, _process_audio)
                if text:
                    await websocket.send_json({"type": "partial", "text": text})

    except WebSocketDisconnect:
        logger.info("WebSocket closed by client for user %s", user_id)
    except Exception as exc:
        logger.exception("WebSocket error for user %s: %s", user_id, exc)
        try:
            await websocket.send_json({"type": "error", "detail": str(exc)})
            await websocket.close()
        except Exception:
            pass
