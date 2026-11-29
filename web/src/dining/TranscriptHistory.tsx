import { useEffect, useRef } from 'react'
import type { TranscriptEntry } from './order'

interface TranscriptHistoryProps {
  entries: TranscriptEntry[]
  onClear: () => void
  onClose: () => void
}

export function TranscriptHistory({ entries, onClear, onClose }: TranscriptHistoryProps) {
  const dialog = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const element = dialog.current
    element?.showModal()
    return () => element?.close()
  }, [])

  return <dialog ref={dialog} className="fooda-history-dialog" aria-labelledby="transcript-title"
    onCancel={event => { event.preventDefault(); onClose() }}>
    <header className="fooda-row fooda-history-header">
      <h2 id="transcript-title">Transcript history</h2>
      <button autoFocus className="fooda-secondary" onClick={onClose}>Close</button>
    </header>
    <p className="fooda-history-help">Text from this visit. Up to 10 entries.</p>
    {entries.length ? <>
      <ol className="fooda-history-list">
        {entries.map((entry, index) => <li key={`${entry.at}-${index}`}>
          <details>
            <summary>
              <span className="fooda-history-meta">
                <strong>{entry.context}</strong>
                <time dateTime={new Date(entry.at).toISOString()}>
                  {new Date(entry.at).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })}
                </time>
              </span>
              <span className="fooda-history-preview">{entry.text}</span>
            </summary>
            <p className="fooda-history-text">{entry.text}</p>
          </details>
        </li>)}
      </ol>
      <footer className="fooda-history-footer">
        <button className="fooda-secondary" onClick={onClear}>Clear history</button>
      </footer>
    </> : <p>No transcripts for this visit yet.</p>}
  </dialog>
}
