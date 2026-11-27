import client from './client'

export const listTranscripts = (skip = 0, limit = 20) =>
  client.get('/transcripts/', { params: { skip, limit } })

export const getTranscript = (id) => client.get(`/transcripts/${id}`)

export const createTranscript = (payload) =>
  client.post('/transcripts/', payload)

export const deleteTranscript = (id) => client.delete(`/transcripts/${id}`)

export const transcribeAudio = (audioBlob) =>
  client.post('/transcripts/transcribe', audioBlob, {
    headers: { 'Content-Type': audioBlob.type || 'audio/webm' },
    // Large audio files can take a while — give it up to 5 minutes
    timeout: 300_000,
  })
