import { StrictMode, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { type Catalog, loadCatalog, useMockCatalog } from './catalog'
import './styles.css'

const formatPrice = new Intl.NumberFormat('en-IN', {
  style: 'currency',
  currency: 'INR',
  maximumFractionDigits: 2,
  minimumFractionDigits: 0,
})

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

  return (
    <main>
      <header>
        <p className="brand">FoodA</p>
        <h1>{catalog?.restaurant.name ?? 'Menu preview'}</h1>
        <p className="context">Fictional restaurant · {useMockCatalog ? 'Mock catalog' : 'No-key preview'}</p>
      </header>
      {loadFailed ? (
        <div role="alert">
          <p>The menu couldn’t load.</p>
          <button onClick={retry}>Try again</button>
        </div>
      ) : catalog ? (
        <section aria-labelledby="menu-title">
          <h2 id="menu-title">Menu</h2>
          <ul className="menu">
            {catalog.items.map((item) => (
              <li key={item.id}>
                <div className="item-heading">
                  <h3>{item.name}</h3>
                  <span>{formatPrice.format(Number(item.price_rupees))}</span>
                </div>
                <p>{item.description}</p>
                <small>{item.available ? item.portion : 'Sold out'}</small>
              </li>
            ))}
          </ul>
        </section>
      ) : (
        <p role="status">Loading the menu…</p>
      )}
    </main>
  )
}

const root = document.querySelector('#root')
if (!root) throw new Error('Missing app root')

createRoot(root).render(<StrictMode><App /></StrictMode>)
