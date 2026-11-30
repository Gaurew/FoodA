export type Screen = 'welcome' | 'craving' | 'menu' | 'cart' | 'order' | 'payment' | 'review' | 'done'

export type VisitDestination = Exclude<Screen, 'done'>

export function visitNavigation({ billSent, paid, requestedBill }: {
  billSent: boolean; paid: boolean; requestedBill?: boolean
}): VisitDestination[] {
  if (paid) return ['order', 'review']
  if (billSent) return ['order', 'payment', 'review']
  if (requestedBill) return ['order', 'review']
  return ['welcome', 'craving', 'menu', 'cart', 'order']
}
