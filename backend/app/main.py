import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine
from .routers import auth, transcripts, ws
from .services.whisper_service import get_model, load_model

# Import models so SQLAlchemy registers them before create_all
from . import models  # noqa: F401

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create database tables
    Base.metadata.create_all(bind=engine)
    # Load Whisper model (may take 10-60s on first run while downloading weights)
    load_model()
    yield


app = FastAPI(
    title="LexiScribe API",
    description="Voice-to-Text Platform — Legal Dictation Assistant",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(transcripts.router, prefix="/transcripts", tags=["transcripts"])
app.include_router(ws.router, tags=["websocket"])


@app.get("/")
async def root():
    return {"message": "Welcome to LexiScribe", "status": "running"}


@app.get("/health")
async def health():
    model_ready = True
    try:
        get_model()
    except RuntimeError:
        model_ready = False
    return {"status": "healthy", "model_ready": model_ready}
