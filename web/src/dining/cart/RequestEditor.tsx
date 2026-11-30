import { useEffect, useRef, useState } from 'react'
import { listenForTurns } from '../voice/voiceCapture'
import { transcribeRecording } from '../voice/voiceApi'

export function RequestEditor({ label, initial, hosted, onSave, onCancel }: {
  label: string
  initial: string
  hosted: boolean
  onSave: (text: string) => void
  onCancel: () => void
}) {
  const [draft, setDraft] = useState(initial)
  const [status, setStatus] = useState('')
  const [recording, setRecording] = useState(false)
  const active = useRef<AbortController | null>(null)

  useEffect(() => () => active.current?.abort(), [])

  async function dictate() {
    if (active.current) {
      active.current.abort()
      active.current = null
      setRecording(false)
      setStatus('')
      return
    }
    const controller = new AbortController()
    active.current = controller
    setRecording(true)
    setStatus('Opening microphone…')
    const stop = () => {
      controller.abort()
      if (active.current !== controller) return
      active.current = null
      setRecording(false)
    }

    try {
      const context = new AudioContext()
      controller.signal.addEventListener('abort', () => { void context.close().catch(() => undefined) }, { once: true })
      await listenForTurns(context, controller.signal, () => setStatus('Listening…'), async audio => {
        setStatus('Transcribing…')
        try {
          const result = await transcribeRecording(audio, controller.signal)
          if (controller.signal.aborted) return
          const text = result.text.trim()
          if (text) setDraft(previous => [previous.trim(), text].filter(Boolean).join(' ').slice(0, 280))
          setStatus(text ? '' : 'No words were recognized.')
        } catch {
          if (!controller.signal.aborted) setStatus('Couldn’t transcribe the request.')
        } finally {
          stop()
        }
      }, () => {
        if (!controller.signal.aborted) setStatus('The microphone disconnected.')
        stop()
      })
    } catch {
      if (!controller.signal.aborted) setStatus('Microphone unavailable. You can type the request.')
      stop()
    }
  }

  return <form className="fooda-note-form" onSubmit={event => {
    event.preventDefault()
    onSave(draft.trim())
  }}>
    <label>{label}
      <textarea autoFocus value={draft} maxLength={280} rows={2} placeholder="e.g. Sauce on the side"
        onChange={event => setDraft(event.target.value)} />
    </label>
    {status && <small role="status">{status}</small>}
    <div className="fooda-controls">
      {hosted && <button type="button" className="fooda-secondary" onClick={() => void dictate()}>
        {recording ? 'Cancel dictation' : 'Dictate request'}
      </button>}
      <button type="submit" disabled={recording}>Save edit</button>
      <button type="button" className="fooda-secondary" onClick={onCancel}>Cancel</button>
    </div>
  </form>
}
