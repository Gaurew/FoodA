export interface DemoOrder {
  lines: Record<string, number>
  notes: Record<string, string>
  request?: string
  stage: OrderStage
  placedAt: number
  stageAt: number
  estimateAt?: number
  eta: string
}

export interface LineItem {
  key: string
  name: string
  qty: number
  price: number
  note?: string
}

export enum OrderStage {
  Sent,
  Acknowledged,
  Preparing,
  Served,
}

export const stages = ['Sent', 'Acknowledged', 'Preparing', 'Served']
export const minute = 60_000

export function remainingMinutes(order: DemoOrder, now: number) {
  const estimate = Number(order.eta)
  if (!Number.isInteger(estimate) || estimate < 1 || estimate > 180) return
  return Math.ceil((estimate * minute - (now - Math.max(order.estimateAt ?? 0, order.stageAt))) / minute)
}

export function preparationMessage(order: DemoOrder, now: number) {
  const remaining = remainingMinutes(order, now)
  if (remaining === undefined) return 'Your order is being prepared.'
  if (remaining <= 0) return 'Your order is still being prepared. Ask staff for an updated estimate.'
  if (remaining === 1) return 'Your order is being prepared. About a minute to go.'
  return `Your order is being prepared. About ${remaining} minutes to go.`
}
export const money = (amount: number) => '₹' + amount.toLocaleString('en-IN')


export interface SharedDishReview {
  text: string
  author?: string
  reorder?: 'yes' | 'no' | 'maybe'
}

export interface OrderReviewTarget {
  key: string
  orderIndex: number
  dish: import('./menuPresentation').Dish
}

export interface OrderTicket {
  order: DemoOrder
  lines: LineItem[]
  reviewTargets: OrderReviewTarget[]
}

export interface TranscriptEntry {
  at: number
  context: string
  text: string
}

export type DemoPayment = 'choose' | 'staff-requested' | 'staff-sent' | 'digital-pending'
