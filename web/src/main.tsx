import { StrictMode, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { type Catalog, loadCatalog, selectedCatalog } from './catalog'
import './styles.css'
import { Walkthrough } from './Walkthrough'
import { money } from './dining/order'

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

  if (catalog && selectedCatalog === 'demo') return <Walkthrough catalog={catalog} />

  const sections = new Map<string, Catalog['items']>()
  for (const item of catalog?.items ?? []) {
    const name = item.category || 'Menu'
    const items = sections.get(name)
    if (items) items.push(item)
    else sections.set(name, [item])
  }

  return (
    <main>
      <header>
        <p className="brand">FoodA</p>
        <h1>{catalog?.restaurant.name ?? 'Menu preview'}</h1>
        {selectedCatalog === 'izipizi' && <>
          <p className="context">Published menu snapshot · {catalog?.restaurant.location ?? 'Kalyani Nagar, Pune'}</p>
          <nav aria-label="Catalog"><a href="./">View demo walkthrough</a></nav>
        </>}
      </header>
      {loadFailed ? (
        <div role="alert">
          <p>The menu couldn’t load.</p>
          <button onClick={retry}>Try again</button>
        </div>
      ) : catalog ? [...sections].map(([category, items]) => (
        <section key={category} aria-label={category}>
          <h2>{category}</h2>
          <ul className="menu">
            {items.map((item) => (
              <li key={item.id}>
                <div className="item-heading">
                  <h3>{item.name}</h3>
                  <span>{item.price_rupees === null ? 'Ask staff' : money(Number(item.price_rupees))}</span>
                </div>
                {item.description && <p>{item.description}</p>}
                {item.ingredients.length > 0 && <p>{item.ingredients.join(', ')}</p>}
                {item.available === false ? <small>Sold out</small> : item.portion && <small>{item.portion}</small>}
                {item.modifiers.length > 0 && (
                  <p><small>{item.modifiers.map(({ label, price_rupees }) =>
                    `${label} (${Number(price_rupees) ? '+' + money(Number(price_rupees)) : 'included'})`
                  ).join(' · ')}</small></p>
                )}
              </li>
            ))}
          </ul>
        </section>
      )) : (
        <p role="status">Loading the menu…</p>
      )}
    </main>
  )
}

const root = document.querySelector('#root')
if (!root) throw new Error('Missing app root')

createRoot(root).render(<StrictMode><App /></StrictMode>)
