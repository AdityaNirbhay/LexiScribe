from datetime import datetime

from pydantic import BaseModel, ConfigDict


class TranscriptCreate(BaseModel):
    title: str | None = None
    content: str
    duration_seconds: int | None = None


class TranscriptOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str | None
    content: str
    duration_seconds: int | None
    created_at: datetime
