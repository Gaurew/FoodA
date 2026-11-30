import { useEffect, useState } from 'react'
import { KeyRound } from 'lucide-react'

const endpoint = '/api/demo/voice/key'

export function PreviewVoiceKey() {
  const [connected, setConnected] = useState(false)
  const [key, setKey] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    void fetch(endpoint, { signal: controller.signal, cache: 'no-store' })
      .then(response => response.ok ? response.json() : null)
      .then(status => { if (!controller.signal.aborted) setConnected(status?.connected === true) })
      .catch(() => undefined)
    return () => controller.abort()
  }, [])

  async function update(remove = false) {
    setBusy(true)
    setError('')
    try {
      const response = await fetch(endpoint, remove ? { method: 'DELETE' } : {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ key: key.trim() }),
      })
      if (!response.ok) throw new Error('Key update failed')
      setKey('')
      window.location.reload()
    } catch {
      setError(remove ? 'Couldn’t remove the key. Try again.' : 'Couldn’t save the key. Check the key and try again.')
      setBusy(false)
    }
  }

  return <form className="preview-voice-key" onSubmit={event => { event.preventDefault(); void update() }}>
    <label htmlFor="preview-sarvam-key"><KeyRound size={16} aria-hidden="true" /> Sarvam API key</label>
    <p>{connected ? 'Your key is saved for this browser session.' : 'Add your own key to try voice.'}</p>
    <input id="preview-sarvam-key" type="password" autoComplete="off" autoCapitalize="none" spellCheck={false}
      minLength={8} maxLength={512} required value={key} placeholder={connected ? 'Replace key' : 'Paste your key'}
      onChange={event => setKey(event.target.value)} />
    <button type="submit" disabled={busy || !key.trim()}>{busy ? 'Updating…' : 'Save & refresh'}</button>
    {connected && <button type="button" disabled={busy} onClick={() => void update(true)}>Remove key</button>}
    {error && <p role="alert">{error}</p>}
  </form>
}
