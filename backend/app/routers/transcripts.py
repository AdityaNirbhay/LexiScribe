import asyncio

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.transcript import Transcript
from ..models.user import User
from ..routers.auth import get_current_user
from ..schemas.transcript import TranscriptCreate, TranscriptOut
from ..services.whisper_service import transcribe_audio_bytes

router = APIRouter()


@router.post("/transcribe")
async def transcribe_audio(
    request: Request,
    current_user: User = Depends(get_current_user),
):
    """Accept raw audio bytes, run Whisper, return transcript text."""
    audio_bytes = await request.body()
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="No audio data received")

    loop = asyncio.get_event_loop()
    text = await loop.run_in_executor(None, transcribe_audio_bytes, audio_bytes)

    if not text:
        raise HTTPException(status_code=422, detail="Could not transcribe audio — was anything said?")

    return {"transcript": text}


@router.get("/", response_model=list[TranscriptOut])
def list_transcripts(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(Transcript)
        .filter(Transcript.user_id == current_user.id)
        .order_by(Transcript.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.get("/{transcript_id}", response_model=TranscriptOut)
def get_transcript(
    transcript_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    transcript = db.get(Transcript, transcript_id)
    if not transcript:
        raise HTTPException(status_code=404, detail="Transcript not found")
    if transcript.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    return transcript


@router.post("/", response_model=TranscriptOut, status_code=status.HTTP_201_CREATED)
def create_transcript(
    payload: TranscriptCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    transcript = Transcript(
        user_id=current_user.id,
        title=payload.title,
        content=payload.content,
        duration_seconds=payload.duration_seconds,
    )
    db.add(transcript)
    db.commit()
    db.refresh(transcript)
    return transcript


@router.delete("/{transcript_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transcript(
    transcript_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    transcript = db.get(Transcript, transcript_id)
    if not transcript:
        raise HTTPException(status_code=404, detail="Transcript not found")
    if transcript.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    db.delete(transcript)
    db.commit()
