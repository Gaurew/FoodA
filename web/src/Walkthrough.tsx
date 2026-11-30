import { useEffect, useMemo, useReducer, useRef, useState } from 'react'
import { ArrowLeft, Utensils } from 'lucide-react'
import { demoTables, selectedCatalog, useMockCatalog, type Catalog } from './catalog'
import { Button } from './components/ui/button'
import { DishCard } from './dining/DishCard'
import { featuredDrinks, featuredFood, type Dish } from './dining/menuPresentation'
import { DiningEntry, DiningHome } from './dining/DiningEntry'
import { DiningMenu, emptyMenuFilters } from './dining/DiningMenu'
import { dietaryConcern } from './dining/craving'
import { StaffDesk } from './dining/staff/StaffDesk'
import { OrderStatus } from './dining/OrderStatus'
import type { DemoOrder, SharedDishReview, TranscriptEntry } from './dining/order'
import { diningVisit, newVisit } from './dining/visit'
import { CartReview } from './dining/cart/CartReview'
import { CravingPanel, type CravingTurn } from './dining/voice/CravingPanel'
import type { CartEdit, DraftLine } from './dining/voice/voiceApi'
import { ProfileSettings } from './dining/ProfileSettings'
import { PaymentPanel } from './dining/PaymentPanel'
import { DishReview } from './dining/DishReview'
import { PhoneSignIn, requestDinerAuth, usePhoneSignIn } from './dining/PhoneSignIn'
import { TranscriptHistory } from './dining/TranscriptHistory'
import { VisitNavigation } from './dining/VisitNavigation'
import type { Screen } from './dining/navigation'
import './walkthrough.css'
import './dining-experience.css'

export function Walkthrough({ catalog }: { catalog: Catalog }) {
  const [screen, setScreen] = useState<Screen>('welcome')
  const [hosted, setHosted] = useState(false)
  const [welcomePlayed, setWelcomePlayed] = useState(false)
  const [cravingDraft, setCravingDraft] = useState<DraftLine[]>([])
  const audioContext = useRef<AudioContext | null>(null)
  const root = useRef<HTMLElement>(null)
  const guestScreen = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (useMockCatalog) return
    const controller = new AbortController()
    void fetch('/api/demo/voice', { signal: controller.signal })
      .then(response => response.ok ? response.json() : null)
      .then(status => { if (!controller.signal.aborted) setHosted(status?.enabled === true) })
      .catch(() => undefined)
    return () => controller.abort()
  }, [])

  function scrollToTop() {
    const preview = root.current?.closest('.preview-viewport')
    if (preview) preview.scrollTo(0, 0)
    else window.scrollTo(0, 0)
  }

  function go(next: Screen) {
    setScreen(next)
    scrollToTop()
  }
  const [staff, setStaff] = useState(() => !usePhoneSignIn && window.location.pathname === '/staff')
  const [signedIn, signIn] = useState(false)
  const [dinerSignedIn, setDinerSignedIn] = useState(false)
  useEffect(() => {
    if (!staff && dinerSignedIn) guestScreen.current?.focus({ preventScroll: true })
  }, [screen, staff, dinerSignedIn])
  const dining = useMemo(() => diningVisit(catalog.items), [catalog.items])
  const [visit, dispatch] = useReducer(dining.reduce, '', newVisit)
  const { table, cart, payment, notice, reviews: visitReviews } = visit
  const { cartLines, tickets, billLines, reviewTargets, cartCount, billTotal, needsStaff,
    orderingBlocked, canRequestBill, requestedBill, billSent, paid } = useMemo(() => dining.view(visit), [dining, visit])
  const [turns, setTurns] = useState<CravingTurn[]>([])
  const [menuFilters, setMenuFilters] = useState(emptyMenuFilters)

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
        // The written introduction is available when audio cannot initialize.
      }
    }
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
    const syncRoute = () => {
      setHistoryOpen(false)
      setStaff(!usePhoneSignIn && window.location.pathname === '/staff')
    }
    window.addEventListener('popstate', syncRoute)
    return () => window.removeEventListener('popstate', syncRoute)
  }, [])

  function showStaff(next: boolean) {
    window.history.pushState(null, '', (next ? '/staff' : '/') + window.location.search)
    setStaff(next)
    scrollToTop()
  }

  const izipizi = selectedCatalog === 'izipizi'
  const heroDish = catalog.items.find(dish => dish.id === (izipizi ? featuredFood[0] : 'ramen_chicken'))
  const features = (izipizi ? [featuredFood[0], featuredDrinks[0]] : ['ramen_chicken', 'lotus_root'])
    .flatMap(id => catalog.items.find(dish => dish.id === id) ?? [])
  const tables = izipizi ? demoTables : catalog.tables
  function startVisit(nextTable: string) {
    dispatch({ type: 'open', table: nextTable })
    setTurns([])
    setWelcomePlayed(false)
    setCravingDraft([])
    setMenuFilters(emptyMenuFilters)
    setTranscripts([])
    go('welcome')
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
    setCravingDraft([])
    go('order')
  }

  function settleBill() {
    dispatch({ type: 'settle-bill' })
    go('review')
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

  function dishCard(dish: Dish) {
    return <DishCard key={dish.id} dish={dish} review={reviews[dish.id]}
      sample={catalog.sample_feedback.find(item => item.item_id === dish.id)}
      orderingBlocked={orderingBlocked} quantity={cart.lines[dish.id] ?? 0}
      onQuantity={delta => changeQuantity(dish.id, delta)} />
  }

  return <main ref={root} className="fooda-demo">
    <header className="fooda-header">
      <div className="dining-brand"><span aria-hidden="true"><Utensils size={18} /></span><strong>Chulbuly</strong></div>
      {(staff || dinerSignedIn) && <>
        <p className="fooda-context"><strong>{catalog.restaurant.name}</strong>{table && <span>{table}</span>}</p>
        <ProfileSettings staff={staff} signedIn={dinerSignedIn} onSignOut={signOutDiner}
          demo={!usePhoneSignIn} unpaid={unpaid} onViewOrders={() => go('order')}
          onSwitchView={() => staff ? resumeDiner() : showStaff(true)} onOpenHistory={() => setHistoryOpen(true)} />
      </>}
    </header>
    {!staff && dinerSignedIn && historyOpen && <TranscriptHistory entries={transcripts}
      onClear={() => setTranscripts([])} onClose={() => setHistoryOpen(false)} />}
    {staff ? <StaffDesk signedIn={signedIn} table={table} firstTable={tables[0].label}
      tickets={tickets} now={now} reviews={visitReviews} called={visit.staff === 'requested'} requestedBill={requestedBill} paid={paid} bill={billTotal}
      onSignIn={() => signIn(true)} onOpenVisit={() => startVisit(tables[0].label)}
      onDinerView={resumeDiner} onUpdateOrder={updateOrder}
      billSent={billSent} payment={payment} onSendPaymentStaff={() => dispatch({ type: 'payment', payment: 'staff-sent' })}
      onHandleStaffCall={() => dispatch({ type: 'send-staff' })}
      onSendBill={() => {
        if (!dining.canSendBill(visit)) return
        dispatch({ type: 'send-bill' })
        go('payment')
      }}
      onSettleBill={settleBill} /> : <>
      {!dinerSignedIn ? usePhoneSignIn ? <section className="fooda-panel fooda-entry">
        <h1>Welcome to {catalog.restaurant.name}</h1>
        {entryTable ? <PhoneSignIn tableId={entryTable.id} onSignIn={signInDiner} />
          : <p role="alert">This table link is unavailable. Ask staff for the table QR.</p>}
      </section> : <DiningEntry restaurant={catalog.restaurant.name} location={catalog.restaurant.location}
        table={entryTable?.label} hero={heroDish} izipizi={izipizi} onStart={signInDiner} onStaff={() => showStaff(true)} />
        : <div className="fooda-guest-shell">
        <VisitNavigation screen={screen} billSent={billSent} paid={paid} cartCount={cartCount}
          onNavigate={next => next === 'craving' ? openConversation() : go(next)} />
        <div ref={guestScreen} tabIndex={-1} className="fooda-screen" data-screen={screen}>
        {screen === 'welcome' && <DiningHome onCraving={openConversation} onMenu={() => openMenu()} features={features} onFeature={dish => openMenu(dish.name)} />}
        {screen === 'craving' && <CravingPanel menu={catalog.items} restaurant={catalog.restaurant.name} turns={turns} renderDish={dishCard}
          hosted={hosted} audioContext={audioContext.current} welcomePlayed={welcomePlayed} onWelcomePlayed={() => setWelcomePlayed(true)}
          orderingBlocked={orderingBlocked} onCartEdits={applyVoiceEdits}
          draft={cravingDraft} onDraft={setCravingDraft}
          onReviewCart={() => go('cart')}
          onAdditionalRequest={note => {
            if (note) {
              recordTranscript('Additional request', note)
              dispatch({ type: 'order-request', text: [visit.orderRequest, note].filter(Boolean).join('; ').slice(0, 280) })
            }
            go('cart')
          }}
          samplePrompt={izipizi ? 'What’s in the chicken ramen?' : 'Something spicy and comforting, with tender chicken'}
          onDietaryConcern={(prompt, staffCheck) => { if (staffCheck || dietaryConcern.test(prompt)) dispatch({ type: 'dietary-concern' }) }}
          onTurn={turn => {
            recordTranscript('Craving', turn.prompt)
            setTurns(previous => [...previous, turn])
          }} />}
        {screen === 'menu' && <DiningMenu items={catalog.items} filters={menuFilters} onFilters={setMenuFilters} renderDish={dishCard} snapshot={izipizi} />}
        {screen === 'cart' && <CartReview lines={cartLines} hosted={hosted} request={visit.orderRequest}
          onRequest={text => dispatch({ type: 'order-request', text })}
          blocked={needsStaff} onStaffHelp={() => go('order')} onQuantity={changeQuantity} onEdit={editLine}
          onRefine={openConversation} onBrowse={() => openMenu()} onPlace={placeOrder} />}
        {screen === 'order' && <OrderStatus tickets={tickets} now={now} reviews={visitReviews}
          paid={paid} called={visit.staff === 'requested'} canRequestBill={canRequestBill} requestedBill={requestedBill} bill={billTotal}
          onReview={() => go('review')} onAddOrder={() => openMenu()}
          staffSent={visit.staff === 'sent'} billSent={billSent} onPayment={() => go('payment')}
          onCallStaff={() => dispatch({ type: 'request-staff' })} onRequestBill={() => dispatch({ type: 'request-bill' })} />}
        {(screen === 'payment' || screen === 'review') && <div className="visit-back">
          <Button variant="ghost" onClick={() => go('order')}><ArrowLeft size={16} aria-hidden="true" /> Back to orders</Button>
        </div>}
        {screen === 'payment' && billSent && !paid && <PaymentPanel
          lines={billLines} total={billTotal}
          payment={payment} onCash={() => dispatch({ type: 'payment', payment: 'staff-requested' })}
          onDemoPay={() => dispatch({ type: 'payment', payment: 'digital-pending' })} onStaffPaid={settleBill} />}
        {screen === 'review' && <DishReview dishes={reviewTargets} bill={billTotal} reviews={visitReviews}
          onTranscript={recordTranscript}
          onShare={(key, review) => {
            const target = reviewTargets.find(item => item.key === key)
            if (!target) return
            setReviews(previous => ({ ...previous, [target.dish.id]: review }))
            dispatch({ type: 'review', key, review })
          }} onDone={() => go('done')} />}
        {screen === 'done' && <section className="fooda-panel"><h1>Thanks for dining with us.</h1><Button variant="outline" onClick={() => go('order')}>View table orders</Button></section>}
        </div>

      </div>}
      <p className="fooda-notice" role="status">{notice}</p>
    </>}
  </main>
}
