import { StrictMode, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { type Catalog, loadCatalog } from './catalog'
import '@fontsource-variable/dm-sans/wght.css'
import '@fontsource-variable/fraunces/wght.css'
import '@fontsource-variable/fraunces/wght-italic.css'
import './styles.css'
import { Walkthrough } from './Walkthrough'
import { PreviewFrame } from './PreviewFrame'
import { Button } from './components/ui/button'

function App() {
  const [catalog, setCatalog] = useState<Catalog>()
  const [loadFailed, setLoadFailed] = useState(false)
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

  function retry() {
    setLoadFailed(false)
    setAttempt(attempt + 1)
  }

  if (catalog) return <Walkthrough catalog={catalog} />

  return <main className="catalog-status">
    <h1>Chulbuly</h1>
    {loadFailed ? <div role="alert">
      <p>The menu couldn’t load.</p>
      <Button onClick={retry}>Try again</Button>
    </div> : <p role="status">Loading the menu…</p>}
  </main>
}

const root = document.querySelector('#root')
if (!root) throw new Error('Missing app root')

createRoot(root).render(<StrictMode><PreviewFrame><App /></PreviewFrame></StrictMode>)
