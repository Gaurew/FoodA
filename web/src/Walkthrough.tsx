import { createPortal } from 'react-dom'
import { useEffect, useMemo, useReducer, useRef, useState } from 'react'
import { ArrowLeft, Utensils } from 'lucide-react'
import { useMockCatalog, type Catalog } from './catalog'
import { Button } from './components/ui/button'
import { DishCard } from './dining/DishCard'
import { featuredDrinks, featuredFood, type Dish } from './dining/menuPresentation'
import { DiningEntry, DiningHome } from './dining/DiningEntry'
import { DiningMenu, emptyMenuFilters } from './dining/DiningMenu'
import { dietaryConcern } from './dining/craving'
import { StaffDesk } from './dining/staff/StaffDesk'
import { OrderStatus } from './dining/OrderStatus'
import type { DemoOrder, SharedDishReview, TranscriptEntry } from './dining/order'
import { diningVisit, newVisit, voiceCartSnapshot } from './dining/visit'
import { CartReview } from './dining/cart/CartReview'
import { CravingPanel, type CravingTurn } from './dining/voice/CravingPanel'
import type { CartEdit } from './dining/voice/voiceApi'
import { ProfileSettings } from './dining/ProfileSettings'
import { PaymentPanel } from './dining/PaymentPanel'
import { DishReview } from './dining/DishReview'
import { PhoneSignIn, requestDinerAuth, usePhoneSignIn } from './dining/PhoneSignIn'
import { TranscriptHistory } from './dining/TranscriptHistory'
import { VisitNavigation } from './dining/VisitNavigation'
import { visitNavigation, type Screen } from './dining/navigation'
import './walkthrough.css'
import './dining-experience.css'

type VisitHistoryEntry = { diningScreen: Screen; visitKey: number; previousDiningScreen?: Screen }

export function Walkthrough({ catalog, hosted, split, staffViewport, onOpenSplit, onCloseSplit }: {
  catalog: Catalog
  hosted: boolean
  split: boolean
  staffViewport: HTMLDivElement | null
  onOpenSplit: () => void
  onCloseSplit: () => void
}) {
  const [screen, setScreen] = useState<Screen>('welcome')
  const [autoListen, setAutoListen] = useState(false)
  const [welcomePlayed, setWelcomePlayed] = useState(false)
  const audioContext = useRef<AudioContext | null>(null)
  const root = useRef<HTMLElement>(null)
  const guestScreen = useRef<HTMLDivElement>(null)
  const visitHistoryKey = useRef(performance.timeOrigin)
  const goingBack = useRef(false)

  function scrollToTop() {
    const preview = root.current?.closest('.preview-viewport')
    if (preview) preview.scrollTo(0, 0)
    else window.scrollTo(0, 0)
  }

  function go(next: Screen, historyMode: 'push' | 'replace' = 'push') {
    if (dinerSignedIn && !staff && next !== screen) {
      const current = window.history.state as VisitHistoryEntry | null
      const entry: VisitHistoryEntry = { diningScreen: next, visitKey: visitHistoryKey.current }
      if (historyMode === 'replace') {
        window.history.replaceState(entry, '')
      } else {
        if (current?.visitKey === entry.visitKey && current.diningScreen === screen) entry.previousDiningScreen = screen
        window.history.pushState(entry, '')
      }
    }
    setScreen(next)
    scrollToTop()
  }
  const [staff, setStaff] = useState(() => !split && !usePhoneSignIn && window.location.pathname === '/staff')
  const [signedIn, signIn] = useState(false)
  const [dinerSignedIn, setDinerSignedIn] = useState(false)
  useEffect(() => {
    if (!staff && dinerSignedIn) guestScreen.current?.focus({ preventScroll: true })
  }, [screen, staff, dinerSignedIn])
  const dining = useMemo(() => diningVisit(catalog.items), [catalog.items])
  const [visit, dispatch] = useReducer(dining.reduce, '', newVisit)
  const { table, cart, payment, notice, reviews: visitReviews } = visit
  const voiceDraft = useMemo(() => voiceCartSnapshot(cart.lines), [cart.lines])
  const { cartLines, tickets, billLines, reviewTargets, cartCount, billTotal, needsStaff,
    orderingBlocked, canRequestBill, requestedBill, billSent, paid } = useMemo(() => dining.view(visit), [dining, visit])
  const [turns, setTurns] = useState<CravingTurn[]>([])
  const [menuFilters, setMenuFilters] = useState(emptyMenuFilters)

  function previousScreenInVisit() {
    const entry = window.history.state as VisitHistoryEntry | null
    if (entry?.visitKey === visitHistoryKey.current && entry.diningScreen === screen) return entry.previousDiningScreen
  }

  const previousScreen = previousScreenInVisit()
  const canGoBack = visitNavigation({ billSent, paid, requestedBill }).some(destination => destination === previousScreen)
  const showBack = ['craving', 'menu', 'cart', 'order'].includes(screen) && (canGoBack || !requestedBill)

  function goBack() {
    if (goingBack.current || previousScreen !== previousScreenInVisit()) return
    if (canGoBack) {
      goingBack.current = true
      window.history.back()
    } else {
      setAutoListen(false)
      go('welcome', 'replace')
    }
  }

  function openMenu(query?: string) {
    if (query !== undefined) setMenuFilters({ ...emptyMenuFilters, query })
    go('menu')
  }

  function openConversation() {
    if (!useMockCatalog && window.AudioContext) {
      try {
        audioContext.current ??= new AudioContext()
        if (audioContext.current.state === 'suspended') void audioContext.current.resume().catch(() => undefined)
      } catch {
        // The conversation panel offers typing when audio cannot initialize.
      }
    }
    setAutoListen(true)
    go('craving')
  }
  const [historyOpen, setHistoryOpen] = useState(false)
  const [reviews, setReviews] = useState<Record<string, SharedDishReview>>({})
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

  useEffect(() => {
    const syncRoute = (event: PopStateEvent) => {
      goingBack.current = false
      setHistoryOpen(false)
      const nextStaff = !split && !usePhoneSignIn && window.location.pathname === '/staff'
      setStaff(nextStaff)
      if (nextStaff || !dinerSignedIn) return
      const destinations: Screen[] = visitNavigation({ billSent, paid, requestedBill })
      if (requestedBill) destinations.push('done')
      const previous = event.state?.visitKey === visitHistoryKey.current ? event.state.diningScreen : 'welcome'
      setAutoListen(false)
      setScreen(destinations.includes(previous) ? previous : 'order')
      scrollToTop()
    }
    const restoreScroll = window.history.scrollRestoration
    window.history.scrollRestoration = 'manual'
    window.addEventListener('popstate', syncRoute)
    return () => {
      window.removeEventListener('popstate', syncRoute)
      window.history.scrollRestoration = restoreScroll
    }
  }, [billSent, dinerSignedIn, paid, requestedBill, split])

  function showStaff(next: boolean) {
    const historyState = next ? null : { diningScreen: screen, visitKey: visitHistoryKey.current }
    window.history.pushState(historyState, '', (next ? '/staff' : '/') + window.location.search)
    setAutoListen(false)
    setStaff(next)
    scrollToTop()
  }

  const heroDish = catalog.items.find(dish => dish.id === featuredFood[0])
  const features = [featuredFood[0], featuredDrinks[0]]
    .flatMap(id => catalog.items.find(dish => dish.id === id) ?? [])
  const tables = catalog.tables
  function startVisit(nextTable: string) {
    visitHistoryKey.current += 1
    if (!staff) window.history.replaceState({ diningScreen: 'welcome', visitKey: visitHistoryKey.current }, '')
    setAutoListen(false)
    dispatch({ type: 'open', table: nextTable })
    setTurns([])
    setWelcomePlayed(false)
    setMenuFilters(emptyMenuFilters)
    setTranscripts([])
    setScreen('welcome')
    scrollToTop()
  }

  function changeQuantity(key: string, delta: number) {
    dispatch({ type: 'quantity', key, delta })
  }

  function applyVoiceEdits(edits: CartEdit[]) {
    if (!dining.canAddVoiceChoices(visit, edits)) return false
    dispatch({ type: 'voice-choices', edits })
    return true
  }

  function editLine(key: string, text: string) {
    recordTranscript('Cart edit · ' + (cartLines.find(line => line.key === key)?.name ?? key), text)
    dispatch({ type: 'cart-note', key, text })
  }

  function updateOrder(index: number, update: Partial<DemoOrder>) {
    const at = Date.now()
    setNow(at)
    dispatch({ type: 'update-order', index, update, at })
  }

  function placeOrder() {
    if (!dining.canPlaceOrder(visit)) return
    const at = Date.now()
    setNow(at)
    dispatch({ type: 'place-order', at })
    go('order')
  }

  function settleBill() {
    if (!billSent || paid) return
    dispatch({ type: 'settle-bill' })
    if (screen !== 'review' && screen !== 'done') go('review')
  }

  const tableId = new URLSearchParams(window.location.search).get('table')
  const entryTable = tableId !== null ? tables.find(candidate => candidate.id === tableId) : tables[0]

  function signInDiner() {
    if (!entryTable) return
    if (table !== entryTable.label) startVisit(entryTable.label)
    setDinerSignedIn(true)
  }

  function resumeDiner() {
    if (table) setDinerSignedIn(true)
    showStaff(false)
  }

  const unpaid = tickets.length > 0 && !paid

  async function signOutDiner() {
    if (unpaid) return
    if (cartCount > 0 && !window.confirm('Leave the table and discard your cart?')) return
    if (usePhoneSignIn) {
      try {
        const response = await requestDinerAuth('sign-out', {})
        if (response.status !== 204) throw new Error('Sign-out failed')
      } catch {
        dispatch({ type: 'notice', notice: 'Couldn’t sign out. Please try again.' })
        return
      }
    }
    startVisit('')
    setDinerSignedIn(false)
  }

  function dishCard(dish: Dish, showPhoto = true) {
    return <DishCard key={dish.id} dish={dish} review={reviews[dish.id]}
      showPhoto={showPhoto}
      orderingBlocked={orderingBlocked} quantity={cart.lines[dish.id] ?? 0}
      onQuantity={delta => changeQuantity(dish.id, delta)} />
  }

  const staffDesk = <StaffDesk signedIn={split || signedIn} table={table} firstTable={(split ? entryTable : undefined)?.label ?? tables[0].label}
      tickets={tickets} now={now} reviews={visitReviews} called={visit.staff === 'requested'} requestedBill={requestedBill} paid={paid} bill={billTotal}
      onSignIn={() => signIn(true)} onOpenVisit={() => startVisit((split ? entryTable : undefined)?.label ?? tables[0].label)}
      onDinerView={split ? undefined : resumeDiner} onUpdateOrder={updateOrder}
      billSent={billSent} payment={payment} onSendPaymentStaff={() => dispatch({ type: 'payment', payment: 'staff-sent' })}
      onHandleStaffCall={() => dispatch({ type: 'send-staff' })}
      onSendBill={() => {
        if (!dining.canSendBill(visit)) return
        dispatch({ type: 'send-bill' })
      }}
      onSettleBill={settleBill} />

  return <>
  <main ref={root} className="fooda-demo">
    <header className="fooda-header">
      <div className="dining-brand"><span aria-hidden="true"><Utensils size={18} /></span><strong>Chulbuly</strong></div>
      {(staff || dinerSignedIn) && <>
        <p className="fooda-context"><strong>{catalog.restaurant.name}</strong>{table && <span>{table}</span>}</p>
        <ProfileSettings staff={staff} signedIn={dinerSignedIn} onSignOut={signOutDiner}
          demo={!usePhoneSignIn} unpaid={unpaid} onViewOrders={() => go('order')}
          onSwitchView={split ? undefined : () => staff ? resumeDiner() : showStaff(true)}
          onCompare={split ? undefined : () => {
            if (staff) resumeDiner()
            onOpenSplit()
          }} onOpenHistory={() => setHistoryOpen(true)} />
      </>}
    </header>
    {!staff && dinerSignedIn && historyOpen && <TranscriptHistory entries={transcripts}
      onClear={() => setTranscripts([])} onClose={() => setHistoryOpen(false)} />}
    {staff ? staffDesk : <>
      {!dinerSignedIn ? usePhoneSignIn ? <section className="fooda-panel fooda-entry">
        <h1>Welcome to {catalog.restaurant.name}</h1>
        {entryTable ? <PhoneSignIn tableId={entryTable.id} onSignIn={signInDiner} />
          : <p role="alert">This table link is unavailable. Ask staff for the table QR.</p>}
      </section> : <DiningEntry restaurant={catalog.restaurant.name} location={catalog.restaurant.location}
        table={entryTable?.label} hero={heroDish} onStart={signInDiner} onStaff={split ? () => { onCloseSplit(); showStaff(true) } : () => showStaff(true)} />
        : <div className="fooda-guest-shell">
        <div ref={guestScreen} tabIndex={-1} className="fooda-screen" data-screen={screen}>
        {showBack && <div className="visit-back">
          <Button variant="ghost" onClick={goBack}><ArrowLeft size={16} aria-hidden="true" /> Back</Button>
        </div>}
        {screen === 'welcome' && <DiningHome onCraving={openConversation} onMenu={() => openMenu()} features={features} onFeature={dish => openMenu(dish.name)} />}
        {screen === 'craving' && <CravingPanel menu={catalog.items} turns={turns} renderDish={dish => dishCard(dish, false)}
          hosted={hosted} audioContext={audioContext.current} welcomePlayed={welcomePlayed} onWelcomePlayed={() => setWelcomePlayed(true)}
          autoListen={autoListen} cartCount={cartCount}
          orderingBlocked={orderingBlocked} onCartEdits={applyVoiceEdits}
          draft={voiceDraft}
          submittedDishIds={[...new Set(reviewTargets.map(target => target.dish.id))]}
          sharedReviews={Object.entries(reviews).map(([item_id, review]) => ({ item_id, text: review.text }))}
          onReviewCart={() => go('cart')}
          samplePrompt="What’s in the chicken ramen?"
          onDietaryConcern={(prompt, staffCheck) => { if (staffCheck || dietaryConcern.test(prompt)) dispatch({ type: 'dietary-concern' }) }}
          onTurn={turn => setTurns(previous => [...previous, turn])} />}
        {screen === 'menu' && <DiningMenu items={catalog.items} filters={menuFilters} onFilters={setMenuFilters} renderDish={dishCard} />}
        {screen === 'cart' && <CartReview lines={cartLines} hosted={hosted} request={visit.orderRequest}
          onRequest={text => dispatch({ type: 'order-request', text })}
          blocked={needsStaff} onStaffHelp={() => go('order')} onQuantity={changeQuantity} onEdit={editLine}
          onRefine={openConversation} onBrowse={() => openMenu()} onPlace={placeOrder} />}
        {screen === 'order' && <OrderStatus tickets={tickets} trackingTime={split ? now : undefined} reviews={visitReviews}
          paid={paid} called={visit.staff === 'requested'} canRequestBill={canRequestBill} requestedBill={requestedBill} bill={billTotal}
          onReview={() => go('review')} onAddOrder={() => openMenu()}
          staffSent={visit.staff === 'sent'} billSent={billSent} onPayment={() => go('payment')}
          onCallStaff={() => dispatch({ type: 'request-staff' })} onRequestBill={() => {
            if (!canRequestBill || requestedBill) return
            dispatch({ type: 'request-bill' })
            go('review')
          }} />}
        {(screen === 'payment' || screen === 'review') && <div className="visit-back">
          <Button variant="ghost" onClick={() => go('order')}><ArrowLeft size={16} aria-hidden="true" /> Back to orders</Button>
        </div>}
        {screen === 'payment' && billSent && !paid && <PaymentPanel
          lines={billLines} total={billTotal}
          payment={payment} onCash={() => dispatch({ type: 'payment', payment: 'staff-requested' })}
          onDemoPay={() => dispatch({ type: 'payment', payment: 'digital-pending' })} onStaffPaid={settleBill} />}
        {screen === 'review' && requestedBill && <DishReview hosted={hosted} dishes={reviewTargets} reviews={visitReviews}
          billStatus={paid ? 'Bill settled' : billSent ? 'Your bill is ready' : 'Bill requested. Staff will bring it to your table.'}
          onViewBill={billSent && !paid ? () => go('payment') : undefined}
          onTranscript={recordTranscript}
          onShare={(key, review) => {
            const target = reviewTargets.find(item => item.key === key)
            if (!requestedBill || !target || visitReviews[key] || !review.text.trim()) return
            setReviews(previous => ({ ...previous, [target.dish.id]: review }))
            dispatch({ type: 'review', key, review })
          }} onDone={() => go('done')} />}
        {screen === 'done' && <section className="fooda-panel">
          <h1>Thanks for dining with us.</h1>
          <p>{Object.keys(visitReviews).length > 0 ? 'Your review helps other diners decide what to try. See you next time!' : 'See you next time!'}</p>
          {!paid && (billSent ? <Button onClick={() => go('payment')}>View bill and pay</Button>
            : <p role="status">Bill requested. Staff will bring it to your table.</p>)}
          <Button variant="outline" onClick={() => go('order')}>View table orders</Button>
        </section>}
        </div>
        <VisitNavigation screen={screen} billSent={billSent} paid={paid} requestedBill={requestedBill} cartCount={cartCount}
          onNavigate={next => next === 'craving' ? openConversation() : go(next)} />
      </div>}
      <p className="fooda-notice" role="status">{notice}</p>
    </>}
  </main>
  {split && staffViewport && createPortal(
    <main className="fooda-demo">
      <header className="fooda-header">
        <div className="dining-brand"><span aria-hidden="true"><Utensils size={18} /></span><strong>Chulbuly</strong></div>
        <p className="fooda-context"><strong>Staff</strong>{table && <span>{table}</span>}</p>
      </header>
      {staffDesk}
    </main>, staffViewport)}
  </>
}
