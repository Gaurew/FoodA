import { StrictMode, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { type Catalog, loadCatalog, useMockCatalog } from './catalog'
import '@fontsource-variable/dm-sans'
import '@fontsource-variable/fraunces'
import './styles.css'
import { Walkthrough } from './Walkthrough'
import { PreviewFrame } from './PreviewFrame'
import { usePhoneSignIn } from './dining/PhoneSignIn'
import { Button } from './components/ui/button'

function App() {
  const [voiceEnabled, setVoiceEnabled] = useState<boolean | null>(null)
  const [catalog, setCatalog] = useState<Catalog>()
  const [loadFailed, setLoadFailed] = useState(false)
  const [split, setSplit] = useState(() => !usePhoneSignIn && new URLSearchParams(window.location.search).get('preview') === 'split')
  const [staffViewport, setStaffViewport] = useState<HTMLDivElement | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    loadCatalog(controller.signal).then(setCatalog).catch(() => {
      if (!controller.signal.aborted) {
        setLoadFailed(true)
      }
    })

    return () => controller.abort()
  }, [attempt])

  useEffect(() => {
    if (useMockCatalog) return
    const controller = new AbortController()
    void fetch('/api/demo/voice', { signal: controller.signal, cache: 'no-store' })
      .then(response => response.ok ? response.json() : null)
      .then(status => {
        if (!controller.signal.aborted && typeof status?.enabled === 'boolean') setVoiceEnabled(status.enabled)
      })
      .catch(() => undefined)
    return () => controller.abort()
  }, [])

  function retry() {
    setLoadFailed(false)
    setAttempt(attempt + 1)
  }

  return <PreviewFrame voiceUnconfigured={voiceEnabled === false} split={split}
    onCloseSplit={() => setSplit(false)} staffViewportRef={setStaffViewport}>
    {catalog ? <Walkthrough catalog={catalog} hosted={voiceEnabled === true} split={split} staffViewport={staffViewport}
      onOpenSplit={() => setSplit(true)} onCloseSplit={() => setSplit(false)} /> : <main className="catalog-status">
    <h1>Chulbuly</h1>
    {loadFailed ? <div role="alert">
      <p>The menu couldn’t load.</p>
      <Button onClick={retry}>Try again</Button>
    </div> : <p role="status">Loading the menu…</p>}
  </main>}
  </PreviewFrame>
}

const root = document.querySelector('#root')
if (!root) throw new Error('Missing app root')

createRoot(root).render(<StrictMode><App /></StrictMode>)
