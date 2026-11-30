import { useState } from 'react'
import { useDictation } from '../voice/useDictation'

export function RequestEditor({ label, initial, hosted, onSave, onCancel }: {
  label: string
  initial: string
  hosted: boolean
  onSave: (text: string) => void
  onCancel: () => void
}) {
  const [draft, setDraft] = useState(initial)
  const { status, recording, dictate } = useDictation(text => {
    setDraft(previous => [previous.trim(), text].filter(Boolean).join(' ').slice(0, 280))
  })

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
