import '../styles/dashboard.css'

function formatDate(iso) {
  return new Date(iso).toLocaleString(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  })
}

function formatDuration(seconds) {
  if (!seconds) return null
  const m = Math.floor(seconds / 60)
  const s = seconds % 60
  return m > 0 ? `${m}m ${s}s` : `${s}s`
}

export default function TranscriptCard({ transcript, onDelete }) {
  const preview =
    transcript.content.length > 200
      ? transcript.content.slice(0, 200) + '…'
      : transcript.content

  return (
    <li className="transcript-card">
      <div className="transcript-card-header">
        <h3 className="transcript-card-title">
          {transcript.title || 'Untitled Recording'}
        </h3>
        <button
          className="btn-delete"
          onClick={() => onDelete(transcript.id)}
          aria-label="Delete transcript"
        >
          ✕
        </button>
      </div>

      <p className="transcript-card-preview">{preview}</p>

      <div className="transcript-card-meta">
        <span>{formatDate(transcript.created_at)}</span>
        {formatDuration(transcript.duration_seconds) && (
          <span>{formatDuration(transcript.duration_seconds)}</span>
        )}
        <button
          className="btn-copy"
          onClick={() => navigator.clipboard.writeText(transcript.content)}
        >
          Copy
        </button>
      </div>
    </li>
  )
}
