import { useEffect, useState } from 'react'
import type { Catalog } from './catalog'
import { DishCard, type Dish, dishPhoto } from './dining/DishCard'
import { StaffDesk } from './dining/StaffDesk'
import { OrderStatus } from './dining/OrderStatus'
import { type DemoOrder, type DemoPayment, type SharedDishReview, type TranscriptEntry, OrderStage, money } from './dining/order'
import { CartReview } from './dining/CartReview'
import { CravingPanel } from './dining/CravingPanel'
import { ProfileSettings } from './dining/ProfileSettings'
import { PaymentPanel } from './dining/PaymentPanel'
import { DishReview } from './dining/DishReview'
import { PhoneSignIn, requestDinerAuth, usePhoneSignIn } from './dining/PhoneSignIn'
import { DinerSignIn } from './dining/DinerSignIn'
import { TranscriptHistory } from './dining/TranscriptHistory'
import './walkthrough.css'

type Screen = 'welcome' | 'craving' | 'recommendations' | 'menu' | 'cart' | 'order' | 'payment' | 'review' | 'done'
const dietaryConcern = /\b(allerg\w*|celiac|cross.contact|gluten.free|nut.free)\b/i

export function Walkthrough({ catalog }: { catalog: Catalog }) {
  const [screen, go] = useState<Screen>('welcome')
  const [staff, setStaff] = useState(() => !usePhoneSignIn && window.location.pathname === '/staff')
  const [signedIn, signIn] = useState(false)
  const [dinerSignedIn, setDinerSignedIn] = useState(false)
  const [table, setTable] = useState('')
  const [intent, setIntent] = useState('')
  const [choices, choose] = useState<string[]>([])
  const [card, setCard] = useState(0)
  const [cart, setCart] = useState<Record<string, number>>({})
  const [orders, setOrders] = useState<DemoOrder[]>([])
  const [requestedBill, requestBill] = useState(false)
  const [called, callStaff] = useState(false)
  const [paid, markPaid] = useState(false)
  const [staffSent, setStaffSent] = useState(false)
  const [billSent, setBillSent] = useState(false)
  const [payment, setPayment] = useState<DemoPayment>('choose')
  const [historyOpen, setHistoryOpen] = useState(false)
  const [reviews, setReviews] = useState<Record<string, SharedDishReview>>({})
  const [visitReviews, setVisitReviews] = useState<Record<string, SharedDishReview>>({})
  const [notice, setNotice] = useState('')
  const [transcripts, setTranscripts] = useState<TranscriptEntry[]>([])
  const [now, setNow] = useState(Date.now)
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 1000)
    return () => window.clearInterval(timer)
  }, [])

  function recordTranscript(context: string, text: string) {
    const trimmed = text.trim().slice(0, 280)
    if (!trimmed) return
    setTranscripts(previous => previous[0]?.context === context && previous[0].text === trimmed
      ? previous : [{ at: Date.now(), context, text: trimmed }, ...previous].slice(0, 10))
  }

  const [notes, setNotes] = useState<Record<string, string>>({})

  useEffect(() => {
    const syncRoute = () => {
      setHistoryOpen(false)
      setStaff(!usePhoneSignIn && window.location.pathname === '/staff')
    }
    window.addEventListener('popstate', syncRoute)
    return () => window.removeEventListener('popstate', syncRoute)
  }, [])

  function showStaff(next: boolean) {
    window.history.pushState(null, '', next ? '/staff' : '/')
    setStaff(next)
  }

  const ramen = catalog.items.find(dish => dish.id === 'ramen_chicken')
  const heroDish = ramen ?? catalog.items[0]
  const available = catalog.items.filter(dish => dish.available)
  const ordered = orders.flatMap((order, orderIndex) => catalog.items
    .filter(dish => Object.entries(order.lines).some(([key, qty]) => key.split(':')[0] === dish.id && qty > 0))
    .map(dish => ({ key: orderIndex + ':' + dish.id, orderIndex, dish })))
  const lineItems = (lines: typeof cart, lineNotes: Record<string, string> = {}) => Object.entries(lines).flatMap(([key, qty]) => {
    const [id, modifier] = key.split(':')
    const dish = available.find(item => item.id === id)
    return dish && qty > 0 ? [{ key, name: dish.name + (modifier ? ' · Mild' : ''), qty, price: Number(dish.price_rupees), note: lineNotes[key] }] : []
  })
  const total = (lines: typeof cart) => lineItems(lines).reduce((sum, line) => sum + line.qty * line.price, 0)
  const allOrdersServed = orders.length > 0 && orders.every(order => order.stage === OrderStage.Served)
  const bill = orders.reduce((sum, order) => sum + total(order.lines), 0)
  const terms: string[] = (intent.toLowerCase() + ' ' + choices.join(' ').toLowerCase()).match(/[a-z]+/g) ?? []
  const matches = available.map(dish => ({
    dish,
    reasons: dish.attributes.filter(attribute => terms.includes(attribute)),
    score: dish.attributes.filter(attribute => terms.includes(attribute)).length +
      dish.aliases.filter(alias => intent.toLowerCase().includes(alias)).length,
  })).filter(match => match.score > 0 && (!terms.includes('vegetarian') || match.dish.attributes.includes('vegetarian')))
    .sort((a, b) => b.score - a.score)
  const current = matches[card % Math.max(1, matches.length)]
  const needsStaff = dietaryConcern.test(intent) || Object.entries(notes).some(([key, note]) => cart[key] > 0 && dietaryConcern.test(note))
  const cartCount = lineItems(cart).reduce((sum, line) => sum + line.qty, 0)

  function startVisit(nextTable: string) {
    setTable(nextTable)
    setIntent('')
    choose([])
    setCart({})
    setOrders([])
    requestBill(false)
    callStaff(false)
    markPaid(false)
    setStaffSent(false)
    setBillSent(false)
    setPayment('choose')
    setVisitReviews({})
    setTranscripts([])
    setNotice('')
    setNotes({})
    setCard(0)
    go('welcome')
  }

  function changeQuantity(key: string, delta: number) {
    const quantity = Math.max(0, (cart[key] ?? 0) + delta)
    setCart(lines => ({ ...lines, [key]: quantity }))
    if (!quantity) setNotes(previous => ({ ...previous, [key]: '' }))
  }

  function editLine(key: string, text: string) {
    recordTranscript('Cart edit · ' + (lineItems(cart).find(line => line.key === key)?.name ?? key), text)
    if (ramen && key === ramen.id && /^make (?:that )?two,? one mild[.!]?$/i.test(text)) {
      setCart(lines => ({ ...lines, [key]: 1, [key + ':mild']: 1 }))
      setNotice('Cart updated to one regular and one mild bowl.')
    } else if (ramen && key === ramen.id && /^make one bowl mild[.!]?$/i.test(text)) {
      changeQuantity(key, -1)
      changeQuantity(key + ':mild', 1)
      setNotice('One bowl changed to mild.')
    } else {
      setNotes(previous => ({ ...previous, [key]: text }))
    }
  }

  function updateOrder(index: number, update: Partial<DemoOrder>) {
    const at = Date.now()
    setNow(at)
    setOrders(previous => previous.map((order, orderIndex) => orderIndex === index ? {
      ...order, ...update,
      stageAt: update.stage === undefined ? order.stageAt : at,
      estimateAt: update.eta === undefined ? order.estimateAt : at,
    } : order))
  }

  function placeOrder() {
    if (!cartCount || !table || paid || billSent || needsStaff) return
    const at = Date.now()
    setNow(at)
    requestBill(false)
    setOrders(previous => [...previous, { lines: cart, notes, stage: OrderStage.Sent, eta: '', placedAt: at, stageAt: at }])
    setCart({})
    setNotes({})
    setNotice('')
    go('order')
  }

  function settleBill() {
    markPaid(true)
    go('review')
  }

  const tableId = new URLSearchParams(window.location.search).get('table')
  const entryTable = tableId ? catalog.tables.find(candidate => candidate.id === tableId) : catalog.tables[0]

  function signInDiner() {
    if (!entryTable) return
    if (!table) startVisit(entryTable.label)
    setDinerSignedIn(true)
  }

  async function signOutDiner() {
    if (usePhoneSignIn) {
      try {
        const response = await requestDinerAuth('sign-out', {})
        if (response.status !== 204) throw new Error('Sign-out failed')
      } catch {
        setNotice('Couldn’t sign out. Please try again.')
        return
      }
      startVisit('')
    }
    setDinerSignedIn(false)
  }

  function dishCard(dish: Dish, reason?: string) {
    return <DishCard key={dish.id} dish={dish} reason={reason} review={reviews[dish.id]}
      sample={catalog.sample_feedback.find(item => item.item_id === dish.id)}
      orderingBlocked={paid || billSent || needsStaff} quantity={cart[dish.id] ?? 0}
      onQuantity={delta => changeQuantity(dish.id, delta)} />
  }

  return <main className="fooda-demo">
    <header className="fooda-header">
      <div><strong>Chulbuly</strong><small>Interactive mock · Fictional café</small></div>
      <ProfileSettings staff={staff} signedIn={dinerSignedIn} onSignOut={signOutDiner}
        demo={!usePhoneSignIn} onSwitchView={() => showStaff(!staff)} onOpenHistory={() => setHistoryOpen(true)} />
    </header>
    {!staff && dinerSignedIn && historyOpen && <TranscriptHistory entries={transcripts}
      onClear={() => setTranscripts([])} onClose={() => setHistoryOpen(false)} />}
    <p className="fooda-context">{catalog.restaurant.name}{table && ' · ' + table}</p>
    {staff ? <StaffDesk signedIn={signedIn} table={table} firstTable={catalog.tables[0].label}
      orders={orders} lineItems={lineItems} now={now} reviewTargets={ordered} reviews={visitReviews} called={called} requestedBill={allOrdersServed && requestedBill} paid={paid} bill={bill}
      onSignIn={() => signIn(true)} onOpenVisit={() => startVisit(catalog.tables[0].label)}
      onPreviewGuest={() => showStaff(false)} onUpdateOrder={updateOrder}
      billSent={billSent} payment={payment} onSendPaymentStaff={() => setPayment('staff-sent')}
      onHandleStaffCall={() => { callStaff(false); setStaffSent(true) }}
      onSendBill={() => {
        if (!allOrdersServed || !requestedBill || billSent || paid) return
        setBillSent(true)
        go('payment')
      }}
      onSettleBill={settleBill} /> : <>
      {!dinerSignedIn ? <section className="fooda-panel fooda-entry">
        {heroDish && <img className="fooda-entry-photo" src={dishPhoto(heroDish)} alt="" />}
        <div className="fooda-entry-body">
        <h1>Welcome to {catalog.restaurant.name}</h1>
        {!entryTable ? <p role="alert">This table link is unavailable. Ask staff for the table QR.</p>
          : usePhoneSignIn ? <PhoneSignIn tableId={entryTable.id} onSignIn={signInDiner} />
            : <DinerSignIn onSignIn={signInDiner} />}
        {!usePhoneSignIn && <a href="/staff" onClick={event => {
          event.preventDefault()
          showStaff(true)
        }}>Staff demo entrance</a>}
        {!usePhoneSignIn && <p><a href="?catalog=izipizi">View Izipizi Street menu</a></p>}
        </div>
      </section> : <div className="fooda-guest-shell">
        {(!paid && !billSent || orders.length > 0) && <nav className="fooda-tabs" aria-label="Visit navigation">
          {!paid && !billSent && <>
            <button aria-current={screen === 'craving' || screen === 'recommendations' ? 'page' : undefined} onClick={() => go('craving')}>Craving</button>
            <button aria-current={screen === 'menu' ? 'page' : undefined} onClick={() => go('menu')}>Menu</button>
            <button aria-current={screen === 'cart' ? 'page' : undefined} onClick={() => go('cart')}>Cart ({cartCount})</button>
          </>}
          {orders.length > 0 && <button aria-current={screen === 'order' ? 'page' : undefined} onClick={() => go('order')}>My orders</button>}
        </nav>}
        <div className="fooda-screen" data-screen={screen}>
        {screen === 'welcome' && <section className="fooda-hero">
          {heroDish && <img src={dishPhoto(heroDish)} alt={heroDish.name + " · illustrative photo"} />}
          <div><h1>Find what hits the spot.</h1>
            <button onClick={() => go('craving')}>Tell us what you’re craving</button>
            <button className="fooda-secondary" onClick={() => go('menu')}>Browse menu</button></div>
        </section>}
        {screen === 'craving' && <CravingPanel intent={intent} choices={choices} onIntent={setIntent}
          onChoice={choice => choose(previous => previous.includes(choice) ? previous.filter(value => value !== choice) : [...previous, choice])}
          onSubmit={() => { recordTranscript('Craving', intent); setCard(0); go('recommendations') }} />}
        {screen === 'recommendations' && <section aria-label="Recommendations">
          <div className="fooda-row"><h1>Worth a try</h1><button className="fooda-secondary" onClick={() => go('craving')}>Keep refining</button></div>
          {needsStaff ? <p role="alert">Ask staff to verify your dietary requirement before ordering.</p> : current ?
            <div onTouchStart={event => { event.currentTarget.dataset.start = String(event.touches[0].clientX) }}
              onTouchEnd={event => {
                const distance = event.changedTouches[0].clientX - Number(event.currentTarget.dataset.start)
                if (Math.abs(distance) > 50) setCard(index => (index + (distance < 0 ? 1 : -1) + matches.length) % matches.length)
              }}>
              {dishCard(current.dish, current.reasons.length ? 'Matches your request for ' + current.reasons.join(', ') + '.' : 'Matches the dish you asked for.')}
            </div> : <p>No close match on this menu. Try a different craving or browse the menu.</p>}
          {matches.length > 1 && !needsStaff && <div className="fooda-controls">
            <button onClick={() => setCard((card - 1 + matches.length) % matches.length)}>Previous dish</button>
            <span>{card + 1} / {matches.length}</span>
            <button onClick={() => setCard((card + 1) % matches.length)}>Next dish</button>
          </div>}
        </section>}
        {screen === 'menu' && <section><h1>Menu</h1><div className="fooda-menu">{catalog.items.map(dish => dishCard(dish))}</div></section>}
        {screen === 'cart' && <CartReview lines={lineItems(cart, notes)} total={total(cart)}
          blocked={needsStaff} onQuantity={changeQuantity} onEdit={editLine}
          onRefine={() => go('craving')} onPlace={placeOrder} />}
        {screen === 'order' && <OrderStatus orders={orders} lineItems={lineItems} now={now} reviewTargets={ordered} reviews={visitReviews}
          paid={paid} called={called} canRequestBill={allOrdersServed} requestedBill={allOrdersServed && requestedBill} bill={bill}
          onReview={() => go('review')} onAddOrder={() => go('menu')}
          staffSent={staffSent} billSent={billSent} onPayment={() => go('payment')}
          onCallStaff={() => { callStaff(true); setStaffSent(false) }} onRequestBill={() => { if (allOrdersServed && !billSent && !paid) requestBill(true) }} />}
        {screen === 'payment' && billSent && !paid && <PaymentPanel
          lines={orders.flatMap(order => lineItems(order.lines, order.notes))} total={bill}
          payment={payment} onCash={() => setPayment('staff-requested')}
          onDemoPay={() => setPayment('digital-pending')} onStaffPaid={settleBill} />}
        {screen === 'review' && <DishReview dishes={ordered} bill={bill} reviews={visitReviews}
          onTranscript={recordTranscript}
          onShare={(key, review) => {
            const target = ordered.find(item => item.key === key)
            if (!target) return
            setReviews(previous => ({ ...previous, [target.dish.id]: review }))
            setVisitReviews(previous => ({ ...previous, [key]: review }))
          }} onDone={() => go('done')} />}
        {screen === 'done' && <section className="fooda-panel"><h1>Thanks for dining with us.</h1></section>}
        </div>

      </div>}
      <p className="fooda-notice" role="status">{notice}</p>
    </>}
  </main>
}
