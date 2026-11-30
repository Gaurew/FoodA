import { dietaryConcern } from './craving'
import { canOrder, type Dish } from './menuPresentation'
import { OrderStage, type DemoOrder, type DemoPayment, type LineItem, type SharedDishReview } from './order'
import type { CartEdit, DraftLine } from './voice/voiceApi'

type Quantities = Record<string, number>
type Notes = Record<string, string>
type Cart = { lines: Quantities; notes: Notes }

export function voiceCartSnapshot(lines: Quantities): DraftLine[] {
  const ids = new Set(Object.keys(lines).map(key => key.split(':')[0]))
  return [...ids].flatMap(item_id => {
    const mild = lines[item_id + ':mild'] ?? 0
    const quantity = (lines[item_id] ?? 0) + mild
    return quantity > 0 && quantity <= 20 ? [{ item_id, quantity, mild }] : []
  }).slice(0, 20)
}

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
  const hasMildOption = (dish: Dish) => dish.modifiers.some(modifier => modifier.id === 'mild' && Number(modifier.price_rupees) === 0)

  function lineItems(lines: Quantities, notes: Notes = {}): LineItem[] {
    return Object.entries(lines).flatMap(([key, qty]) => {
      const [id, modifier] = key.split(':')
      const dish = available.get(id)
      return dish && qty > 0
        ? [{ key, name: dish.name + (modifier ? ' · Mild' : ''), qty, price: Number(dish.price_rupees),
            note: [...new Set([modifier === 'mild' && !hasMildOption(dish) ? 'Please prepare mild' : '',
              ...notes[key]?.split('. ') ?? []].filter(Boolean))].join('. ') }]
        : []
    })
  }

  function cartNeedsStaff(visit: Visit) {
    return visit.dietaryConcern || dietaryConcern.test(visit.orderRequest) || Object.entries(visit.cart.notes)
      .some(([key, note]) => visit.cart.lines[key] > 0 && dietaryConcern.test(note))
  }

  function orderingBlocked(visit: Visit) {
    return visit.bill !== 'idle' || cartNeedsStaff(visit)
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

  function voiceChoices(visit: Visit, edits: CartEdit[]) {
    if (!visit.table || orderingBlocked(visit) || !edits.length) return
    const lines = { ...visit.cart.lines }
    for (const edit of edits) {
      const dish = available.get(edit.item_id)
      if (!dish || !['add', 'set'].includes(edit.operation) || !Number.isInteger(edit.quantity)
        || edit.quantity < (edit.operation === 'set' ? 0 : 1) || edit.quantity > 20
        || !Number.isInteger(edit.mild) || edit.mild < 0 || edit.mild > edit.quantity
        || (edit.mild > 0 && dish.id !== 'soup_noodles_tori_paitan_ramen' && !hasMildOption(dish))) return
      const mildKey = edit.item_id + ':mild'
      const regular = (edit.operation === 'add' ? lines[edit.item_id] ?? 0 : 0) + edit.quantity - edit.mild
      const mild = (edit.operation === 'add' ? lines[mildKey] ?? 0 : 0) + edit.mild
      if (regular + mild > 20) return
      lines[edit.item_id] = regular
      lines[mildKey] = mild
    }
    return lines
  }

  function canAddVoiceChoices(visit: Visit, edits: CartEdit[]) {
    return voiceChoices(visit, edits) !== undefined
  }

  function reduce(visit: Visit, action: VisitAction): Visit {
    switch (action.type) {
      case 'open':
        return newVisit(action.table)
      case 'quantity':
        return { ...visit, cart: updateQuantity(visit.cart, action.key, action.delta) }
      case 'voice-choices': {
        const lines = voiceChoices(visit, action.edits)
        if (!lines) return visit
        const notes = Object.fromEntries(Object.entries(visit.cart.notes).filter(([key]) => lines[key] > 0))
        return { ...visit, cart: { lines, notes } }
      }
      case 'cart-note': {
        const { key, text } = action
        const { cart } = visit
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
        return visit.bill === 'sent' ? { ...visit, bill: 'paid' } : visit
      case 'payment':
        return { ...visit, payment: action.payment }
      case 'review': {
        if (visit.bill === 'idle' || visit.reviews[action.key] || !action.review.text.trim()) return visit
        const [index, id] = action.key.split(':')
        const order = visit.orders[Number(index)]
        if (order?.stage !== OrderStage.Served || !Object.entries(order.lines).some(([key, qty]) => qty > 0 && key.split(':')[0] === id)) return visit
        return { ...visit, reviews: { ...visit.reviews, [action.key]: action.review } }
      }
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
