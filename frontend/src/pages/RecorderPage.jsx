import { useCallback, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { createTranscript, transcribeAudio } from '../api/transcripts'
import '../styles/recorder.css'

export default function RecorderPage() {
  // idle → requesting → recording → transcribing → done | error
  const [status, setStatus] = useState('idle')
  const [transcript, setTranscript] = useState('')
  const [errorMsg, setErrorMsg] = useState('')
  const [title, setTitle] = useState('')
  const [elapsed, setElapsed] = useState(0)

  const mediaRecorderRef = useRef(null)
  const streamRef = useRef(null)
  const chunksRef = useRef([])
  const timerRef = useRef(null)
  const startTimeRef = useRef(null)

  const startRecording = useCallback(async () => {
    setStatus('requesting')
    setTranscript('')
    setErrorMsg('')
    setElapsed(0)

    let stream
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      streamRef.current = stream
    } catch (err) {
      setStatus('error')
      setErrorMsg(
        err.name === 'NotAllowedError'
          ? 'Microphone access denied. Allow microphone access in your browser settings.'
          : `Could not access microphone: ${err.message}`
      )
      return
    }

    chunksRef.current = []

    const recorder = new MediaRecorder(stream, {
      mimeType: MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
        ? 'audio/webm;codecs=opus'
        : 'audio/webm',
    })
    mediaRecorderRef.current = recorder

    // Collect all chunks into one blob
    recorder.ondataavailable = (e) => {
      if (e.data.size > 0) chunksRef.current.push(e.data)
    }

    recorder.onstop = async () => {
      const audioBlob = new Blob(chunksRef.current, { type: recorder.mimeType })
      const duration = startTimeRef.current
        ? Math.round((Date.now() - startTimeRef.current) / 1000)
        : null

      setStatus('transcribing')

      try {
        const res = await transcribeAudio(audioBlob)
        const text = res.data.transcript

        setTranscript(text)

        // Auto-save to dashboard
        await createTranscript({
          title: title.trim() || null,
          content: text,
          duration_seconds: duration,
        })

        setStatus('done')
      } catch (err) {
        const detail = err.response?.data?.detail
        setStatus('error')
        setErrorMsg(detail || 'Transcription failed. Please try again.')
      }
    }

    // Record without timeslice — collect everything into one clean blob
    recorder.start()
    startTimeRef.current = Date.now()
    setStatus('recording')

    // Elapsed timer for display
    timerRef.current = setInterval(() => {
      setElapsed(Math.floor((Date.now() - startTimeRef.current) / 1000))
    }, 1000)
  }, [title])

  const stopRecording = useCallback(() => {
    clearInterval(timerRef.current)
    mediaRecorderRef.current?.stop()
    streamRef.current?.getTracks().forEach((t) => t.stop())
  }, [])

  const reset = useCallback(() => {
    setStatus('idle')
    setTranscript('')
    setErrorMsg('')
    setTitle('')
    setElapsed(0)
  }, [])

  const fmtTime = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`

  return (
    <div className="recorder-page">
      <header className="recorder-header">
        <Link to="/dashboard" className="btn-ghost">
          ← Dashboard
        </Link>
        <h1>New Recording</h1>
      </header>

      <div className="recorder-body">
        <input
          className="title-input"
          placeholder="Recording title (optional)"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          disabled={status !== 'idle' && status !== 'error' && status !== 'done'}
        />

        {errorMsg && (
          <div className="error-banner" role="alert">
            {errorMsg}
            <button className="btn-ghost" style={{ marginLeft: '1rem' }} onClick={reset}>
              Try again
            </button>
          </div>
        )}

        <div className="recorder-controls">
          {status === 'idle' && (
            <button className="btn-record" onClick={startRecording}>
              <span className="btn-record-dot" />
              Start Recording
            </button>
          )}

          {status === 'recording' && (
            <>
              <button className="btn-stop" onClick={stopRecording}>
                <span className="btn-stop-square" />
                Stop Recording
              </button>
              <div className="recording-indicator">
                <span className="pulse-dot" />
                Recording &nbsp;{fmtTime(elapsed)}
              </div>
            </>
          )}

          {status === 'transcribing' && (
            <div className="transcribing-state">
              <div className="spinner" />
              <span>Transcribing your recording…</span>
              <p className="transcribing-hint">
                This may take a moment depending on the length of your recording.
              </p>
            </div>
          )}

          {status === 'requesting' && (
            <div className="status-label">Requesting microphone…</div>
          )}

          {status === 'done' && (
            <div className="done-actions">
              <span className="done-badge">✓ Saved to Dashboard</span>
              <button className="btn-primary" onClick={reset}>
                New Recording
              </button>
            </div>
          )}
        </div>

        {transcript && (
          <div className="transcript-display" aria-live="polite">
            {transcript}
          </div>
        )}

        {!transcript && status === 'idle' && (
          <div className="transcript-display empty">
            Your transcript will appear here after recording.
          </div>
        )}

        {transcript && (
          <div className="transcript-actions">
            <button
              className="btn-ghost"
              onClick={() => navigator.clipboard.writeText(transcript)}
            >
              Copy to Clipboard
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
