import { dietaryConcern } from './craving'
import { canOrder, type Dish } from './menuPresentation'
import { OrderStage, type DemoOrder, type DemoPayment, type LineItem, type SharedDishReview } from './order'
import type { CartEdit } from './voice/voiceApi'

type Quantities = Record<string, number>
type Notes = Record<string, string>
type Cart = { lines: Quantities; notes: Notes }

export function newVisit(table = '') {
  return {
    table,
    cart: { lines: {}, notes: {} } as Cart,
    orders: [] as DemoOrder[],
    orderRequest: '',
    reviews: {} as Record<string, SharedDishReview>,
    dietaryConcern: false,
    staff: 'idle' as 'idle' | 'requested' | 'sent',
    bill: 'idle' as 'idle' | 'requested' | 'sent' | 'paid',
    payment: 'choose' as DemoPayment,
    notice: '',
  }
}

type Visit = ReturnType<typeof newVisit>
type VisitAction =
  | { type: 'open'; table: string }
  | { type: 'quantity'; key: string; delta: number }
  | { type: 'voice-choices'; edits: CartEdit[] }
  | { type: 'cart-note'; key: string; text: string }
  | { type: 'dietary-concern' }
  | { type: 'order-request'; text: string }
  | { type: 'place-order'; at: number }
  | { type: 'update-order'; index: number; update: Partial<DemoOrder>; at: number }
  | { type: 'request-staff' | 'send-staff' | 'request-bill' | 'send-bill' | 'settle-bill' }
  | { type: 'payment'; payment: DemoPayment }
  | { type: 'review'; key: string; review: SharedDishReview }
  | { type: 'notice'; notice: string }

function updateQuantity(cart: Cart, key: string, delta: number): Cart {
  const quantity = Math.max(0, (cart.lines[key] ?? 0) + delta)
  return {
    lines: { ...cart.lines, [key]: quantity },
    notes: quantity ? cart.notes : { ...cart.notes, [key]: '' },
  }
}

export function diningVisit(menu: Dish[]) {
  const available = new Map(menu.filter(canOrder).map(dish => [dish.id, dish]))
  const ramen = available.get('ramen_chicken')

  function lineItems(lines: Quantities, notes: Notes = {}): LineItem[] {
    return Object.entries(lines).flatMap(([key, qty]) => {
      const [id, modifier] = key.split(':')
      const dish = available.get(id)
      return dish && qty > 0
        ? [{ key, name: dish.name + (modifier ? ' · Mild' : ''), qty, price: Number(dish.price_rupees), note: notes[key] }]
        : []
    })
  }

  function cartNeedsStaff(visit: Visit) {
    return visit.dietaryConcern || dietaryConcern.test(visit.orderRequest) || Object.entries(visit.cart.notes)
      .some(([key, note]) => visit.cart.lines[key] > 0 && dietaryConcern.test(note))
  }

  function orderingBlocked(visit: Visit) {
    return visit.bill === 'sent' || visit.bill === 'paid' || cartNeedsStaff(visit)
  }

  function allOrdersServed(visit: Visit) {
    return visit.orders.length > 0 && visit.orders.every(order => order.stage === OrderStage.Served)
  }

  function canSendBill(visit: Visit) {
    return visit.bill === 'requested' && allOrdersServed(visit)
  }

  function canPlaceOrder(visit: Visit) {
    return !!visit.table && !orderingBlocked(visit) && lineItems(visit.cart.lines).length > 0
  }

  function canAddVoiceChoices(visit: Visit, edits: CartEdit[]) {
    return !!visit.table && !orderingBlocked(visit) && edits.every(edit => {
      const dish = available.get(edit.item_id)
      return dish && edit.operation === 'add' && Number.isInteger(edit.quantity) && edit.quantity >= 1 && edit.quantity <= 20
        && Number.isInteger(edit.mild) && edit.mild >= 0 && edit.mild <= edit.quantity
        && (edit.mild === 0 || dish.modifiers.some(modifier => modifier.id === 'mild' && Number(modifier.price_rupees) === 0))
    })
  }

  function reduce(visit: Visit, action: VisitAction): Visit {
    switch (action.type) {
      case 'open':
        return newVisit(action.table)
      case 'quantity':
        return { ...visit, cart: updateQuantity(visit.cart, action.key, action.delta) }
      case 'voice-choices': {
        if (!canAddVoiceChoices(visit, action.edits)) return visit
        const lines = { ...visit.cart.lines }
        for (const { item_id, quantity, mild } of action.edits) {
          lines[item_id] = (lines[item_id] ?? 0) + quantity - mild
          const mildKey = item_id + ':mild'
          if (mild) lines[mildKey] = (lines[mildKey] ?? 0) + mild
        }
        const notes = Object.fromEntries(Object.entries(visit.cart.notes).filter(([key]) => lines[key] > 0))
        return { ...visit, cart: { lines, notes } }
      }
      case 'cart-note': {
        const { key, text } = action
        const { cart } = visit
        if (ramen && key === ramen.id && /^make (?:that )?two,? one mild[.!]?$/i.test(text)) {
          return { ...visit, cart: { ...cart, lines: { ...cart.lines, [key]: 1, [key + ':mild']: 1 } },
            notice: 'Cart updated to one regular and one mild bowl.' }
        }
        if (ramen && key === ramen.id && /^make one bowl mild[.!]?$/i.test(text)) {
          return { ...visit, cart: updateQuantity(updateQuantity(cart, key, -1), key + ':mild', 1),
            notice: 'One bowl changed to mild.' }
        }
        return { ...visit, cart: { ...cart, notes: { ...cart.notes, [key]: text } } }
      }
      case 'order-request':
        return { ...visit, orderRequest: action.text }
      case 'dietary-concern':
        return { ...visit, dietaryConcern: true }
      case 'place-order': {
        if (!canPlaceOrder(visit)) return visit
        const order = { ...visit.cart, request: visit.orderRequest || undefined, stage: OrderStage.Sent, eta: '', placedAt: action.at, stageAt: action.at }
        return { ...visit, orders: [...visit.orders, order], cart: { lines: {}, notes: {} }, orderRequest: '', bill: 'idle', notice: '' }
      }
      case 'update-order':
        return { ...visit, orders: visit.orders.map((order, index) => index === action.index ? {
          ...order, ...action.update,
          stageAt: action.update.stage === undefined ? order.stageAt : action.at,
          estimateAt: action.update.eta === undefined ? order.estimateAt : action.at,
        } : order) }
      case 'request-staff':
        return { ...visit, staff: 'requested' }
      case 'send-staff':
        return { ...visit, staff: 'sent' }
      case 'request-bill':
        return allOrdersServed(visit) && visit.bill === 'idle' ? { ...visit, bill: 'requested' } : visit
      case 'send-bill':
        return canSendBill(visit) ? { ...visit, bill: 'sent' } : visit
      case 'settle-bill':
        return { ...visit, bill: 'paid' }
      case 'payment':
        return { ...visit, payment: action.payment }
      case 'review':
        return { ...visit, reviews: { ...visit.reviews, [action.key]: action.review } }
      case 'notice':
        return { ...visit, notice: action.notice }
    }
  }

  function view(visit: Visit) {
    const cartLines = lineItems(visit.cart.lines, visit.cart.notes)
    const total = (lines: LineItem[]) => lines.reduce((sum, line) => sum + line.qty * line.price, 0)
    const tickets = visit.orders.map((order, orderIndex) => {
      const ids = new Set(Object.entries(order.lines).filter(([, qty]) => qty > 0).map(([key]) => key.split(':')[0]))
      const reviewTargets = menu.filter(dish => ids.has(dish.id))
        .map(dish => ({ key: orderIndex + ':' + dish.id, orderIndex, dish }))
      return { order, lines: lineItems(order.lines, order.notes), reviewTargets }
    })
    const billLines = tickets.flatMap(ticket => ticket.lines)
    const served = allOrdersServed(visit)
    return {
      cartLines, tickets, billLines, reviewTargets: tickets.flatMap(ticket => ticket.reviewTargets),
      cartCount: cartLines.reduce((sum, line) => sum + line.qty, 0),
      billTotal: total(billLines),
      needsStaff: cartNeedsStaff(visit),
      orderingBlocked: orderingBlocked(visit),
      canRequestBill: served,
      requestedBill: served && visit.bill !== 'idle',
      billSent: visit.bill === 'sent' || visit.bill === 'paid',
      paid: visit.bill === 'paid',
    }
  }

  return { reduce, view, canPlaceOrder, canSendBill, canAddVoiceChoices }
}
