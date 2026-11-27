import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { deleteTranscript, listTranscripts } from '../api/transcripts'
import TranscriptCard from '../components/TranscriptCard'
import { useAuth } from '../contexts/AuthContext'
import '../styles/dashboard.css'

export default function DashboardPage() {
  const { user, logout } = useAuth()
  const [transcripts, setTranscripts] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    listTranscripts()
      .then((res) => setTranscripts(res.data))
      .catch(() => setError('Failed to load transcripts.'))
      .finally(() => setLoading(false))
  }, [])

  const handleDelete = async (id) => {
    if (!window.confirm('Delete this transcript?')) return
    try {
      await deleteTranscript(id)
      setTranscripts((prev) => prev.filter((t) => t.id !== id))
    } catch {
      setError('Failed to delete transcript.')
    }
  }

  return (
    <div className="dashboard-page">
      <header className="dashboard-header">
        <div className="header-brand">
          <span className="header-icon">🎙</span>
          <span className="header-title">LexiScribe</span>
        </div>
        <div className="header-actions">
          <span className="header-user">{user?.full_name || user?.email}</span>
          <Link className="btn-primary" to="/record">
            + New Recording
          </Link>
          <button className="btn-ghost" onClick={logout}>
            Logout
          </button>
        </div>
      </header>

      <main className="dashboard-main">
        <h2 className="dashboard-heading">Your Transcripts</h2>

        {error && (
          <div className="error-banner" role="alert">
            {error}
          </div>
        )}

        {loading ? (
          <div className="loading-state">Loading transcripts…</div>
        ) : transcripts.length === 0 ? (
          <div className="empty-state">
            <p>No transcripts yet.</p>
            <Link to="/record" className="btn-primary">
              Start your first recording
            </Link>
          </div>
        ) : (
          <ul className="transcript-list">
            {transcripts.map((t) => (
              <TranscriptCard key={t.id} transcript={t} onDelete={handleDelete} />
            ))}
          </ul>
        )}
      </main>
    </div>
  )
}
