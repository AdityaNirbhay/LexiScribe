# 🎙 LexiScribe — Voice to Text Platform

LexiScribe is a local, privacy-first voice-to-text web application. Record your voice, get an accurate transcript powered by **OpenAI Whisper running entirely on your machine** — no cloud API, no data leaving your computer.

Built for legal dictation, meeting notes, and anywhere you need fast, accurate transcription.

---

## ✨ Features

- 🎤 **One-click recording** — start speaking, stop when done
- 🤖 **Local AI transcription** — Whisper `small` model runs on your CPU, fully offline
- 👤 **User accounts** — register, log in, your transcripts are private
- 📋 **Dashboard** — all your transcripts saved and searchable
- 📋 **Copy to clipboard** — one click to copy any transcript
- 🗑️ **Delete transcripts** — manage your history
- 🌙 **Dark theme** — easy on the eyes

---

## 🛠 Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python · FastAPI · SQLAlchemy · SQLite |
| AI / STT | [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (`small` model, CPU, int8) |
| Auth | JWT (python-jose) · bcrypt (passlib) |
| Frontend | React 19 · Vite 8 · React Router |
| Audio | Browser MediaRecorder API · PyAV (audio decode) |

---

## 📋 Prerequisites

Before you start, make sure you have:

- **Python 3.11+** — [python.org](https://python.org)
- **Node.js 18+** — [nodejs.org](https://nodejs.org)
- **ffmpeg** — needed for audio decoding (or the bundled PyAV handles it automatically)

> **Note:** On first startup, the Whisper `small` model (~240 MB) is downloaded automatically from HuggingFace. This only happens once.

---

## 🚀 Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/AdityaNirbhay/LexiScribe.git
cd LexiScribe
```

### 2. Set up the backend

```bash
cd backend

# Create and activate a virtual environment
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file inside the `backend/` folder:

```bash
# backend/.env
SECRET_KEY=your_random_secret_key_here_make_it_long
WHISPER_MODEL_SIZE=small
WHISPER_DEVICE=cpu
WHISPER_COMPUTE_TYPE=int8
```

> **Tip:** Generate a secret key with:
> ```bash
> python -c "import secrets; print(secrets.token_hex(32))"
> ```

### 4. Start the backend

```bash
# From the backend/ directory, with venv activated
uvicorn app.main:app --reload --port 8000
```

The first time you run this, it downloads the Whisper model — wait for the log line:
```
INFO - Whisper model loaded.
```

The API will be available at `http://localhost:8000`.  
Interactive docs: `http://localhost:8000/docs`

### 5. Set up and start the frontend

Open a **new terminal**:

```bash
cd frontend
npm install
npm run dev
```

The app opens at **`http://localhost:5173`**.

---

## 📖 How to Use

1. **Register** — go to `/register` and create an account with your email and password
2. **Login** — sign in at `/login`
3. **Record** — click **New Recording** on the dashboard
4. **Speak** — click **Start Recording** and dictate your text
5. **Stop** — click **Stop Recording** when done
6. **Wait** — LexiScribe transcribes your audio (a few seconds to a minute depending on length)
7. **Done** — the transcript appears and is automatically saved to your dashboard

---

## ⚙️ Configuration

All settings are controlled via `backend/.env`:

| Variable | Default | Description |
|----------|---------|-------------|
| `SECRET_KEY` | *(required)* | JWT signing key — use a long random string |
| `WHISPER_MODEL_SIZE` | `small` | Whisper model: `tiny`, `base`, `small`, `medium`, `large` |
| `WHISPER_DEVICE` | `cpu` | `cpu` or `cuda` (requires NVIDIA GPU + CUDA) |
| `WHISPER_COMPUTE_TYPE` | `int8` | `int8` (CPU), `float16` (GPU) |
| `DATABASE_URL` | `sqlite:///./lexiscribe.db` | Database connection string |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` | JWT token lifetime (24 hours) |

### Model size trade-offs

| Model | Size | Speed (CPU) | Accuracy |
|-------|------|-------------|----------|
| `tiny` | ~39 MB | ~10× real-time | Good |
| `base` | ~74 MB | ~5× real-time | Better |
| `small` | ~244 MB | ~2× real-time | Great ✅ |
| `medium` | ~769 MB | ~1× real-time | Excellent |
| `large` | ~1.5 GB | Slower than real-time | Best |

> `small` is the recommended default — a good balance of speed and accuracy for dictation.

### GPU Acceleration (optional)

If you have an NVIDIA GPU with CUDA:

```env
WHISPER_DEVICE=cuda
WHISPER_COMPUTE_TYPE=float16
```

Install the CUDA version of `ctranslate2`:
```bash
pip install ctranslate2[cuda]
```

---

## 📁 Project Structure

```
LexiScribe/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, startup, CORS
│   │   ├── config.py            # Settings (pydantic-settings)
│   │   ├── database.py          # SQLAlchemy engine + session
│   │   ├── security.py          # JWT + bcrypt helpers
│   │   ├── models/
│   │   │   ├── user.py          # User ORM model
│   │   │   └── transcript.py    # Transcript ORM model
│   │   ├── schemas/
│   │   │   ├── auth.py          # Pydantic request/response schemas
│   │   │   └── transcript.py
│   │   ├── routers/
│   │   │   ├── auth.py          # /auth/register, /auth/login, /auth/me
│   │   │   ├── transcripts.py   # /transcripts/ CRUD + /transcripts/transcribe
│   │   │   └── ws.py            # WebSocket (kept for future use)
│   │   └── services/
│   │       └── whisper_service.py  # Whisper model loading + transcription
│   ├── requirements.txt
│   └── .env                     # ← create this (not committed)
│
└── frontend/
    ├── src/
    │   ├── api/                 # axios wrappers (auth, transcripts)
    │   ├── contexts/            # AuthContext (JWT state)
    │   ├── pages/               # Login, Register, Dashboard, Recorder
    │   ├── components/          # ProtectedRoute, TranscriptCard
    │   └── styles/              # CSS (dark theme, design tokens)
    ├── package.json
    └── vite.config.js           # Vite + /api proxy to backend
```

---

## 🔌 API Reference

The backend exposes a REST API. Interactive docs are at `http://localhost:8000/docs`.

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/auth/register` | No | Create account |
| `POST` | `/auth/login` | No | Get JWT token |
| `GET` | `/auth/me` | Yes | Get current user |
| `POST` | `/transcripts/transcribe` | Yes | Upload audio → get transcript |
| `GET` | `/transcripts/` | Yes | List your transcripts |
| `GET` | `/transcripts/{id}` | Yes | Get one transcript |
| `POST` | `/transcripts/` | Yes | Save a transcript |
| `DELETE` | `/transcripts/{id}` | Yes | Delete a transcript |
| `GET` | `/health` | No | Health check |

---

## 🐛 Troubleshooting

**"Whisper model not loaded" error**  
Wait for the backend to finish loading on startup. Check the terminal for `Whisper model loaded.`

**Microphone access denied**  
Allow microphone access in your browser settings for `localhost`.

**Transcription returns empty**  
Make sure you spoke clearly and the microphone was working. Check your browser's microphone permissions.

**Backend won't start — `email-validator` error**  
```bash
pip install "pydantic[email]"
```

**Slow transcription**  
Switch to a smaller model in `.env` (`WHISPER_MODEL_SIZE=tiny` or `base`), or use GPU acceleration.

---

## 📄 License

MIT — do whatever you want with it.

---

## 🙏 Credits

- [faster-whisper](https://github.com/SYSTRAN/faster-whisper) — CTranslate2-based Whisper inference
- [OpenAI Whisper](https://github.com/openai/whisper) — the underlying model
- [FastAPI](https://fastapi.tiangolo.com/) — backend framework
- [React](https://react.dev/) + [Vite](https://vitejs.dev/) — frontend
