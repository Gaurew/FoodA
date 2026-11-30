export type Screen = 'welcome' | 'craving' | 'menu' | 'cart' | 'order' | 'payment' | 'review' | 'done'

export type VisitDestination = Exclude<Screen, 'done'>

export function visitNavigation({ billSent, paid }: { billSent: boolean; paid: boolean }): VisitDestination[] {
  if (paid) return ['order', 'review']
  if (billSent) return ['order', 'payment']
  return ['welcome', 'craving', 'menu', 'cart', 'order']
}
