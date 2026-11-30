import { BookOpen, House, MessageCircle, ReceiptText, ShoppingBag, Star, Wallet } from 'lucide-react'
import { Button } from '../components/ui/button'
import { visitNavigation, type Screen } from './navigation'

const destinations = {
  welcome: { label: 'Home', Icon: House },
  craving: { label: 'Ask', Icon: MessageCircle },
  menu: { label: 'Menu', Icon: BookOpen },
  cart: { label: 'Cart', Icon: ShoppingBag },
  order: { label: 'Orders', Icon: ReceiptText },
  payment: { label: 'Bill', Icon: Wallet },
  review: { label: 'Review', Icon: Star },
}

export function VisitNavigation({ screen, billSent, paid, requestedBill, cartCount, onNavigate }: {
  screen: Screen
  billSent: boolean
  paid: boolean
  requestedBill: boolean
  cartCount: number
  onNavigate: (screen: Screen) => void
}) {
  return <nav className="fooda-tabs" aria-label="Visit navigation">
    {visitNavigation({ billSent, paid, requestedBill }).map(destination => {
      const { label, Icon } = destinations[destination]
      const count = destination === 'cart' ? cartCount : 0

      return <Button key={destination} variant="ghost" aria-current={screen === destination ? 'page' : undefined}
        aria-label={count ? `Cart, ${count} ${count === 1 ? 'item' : 'items'}` : undefined} onClick={() => {
          if (screen !== destination) onNavigate(destination)
        }}>
        <span className="visit-tab-icon" aria-hidden="true">
          <Icon size={19} />
          {count > 0 && <span className="tab-count">{count > 99 ? '99+' : count}</span>}
        </span>
        {label}
      </Button>
    })}
  </nav>
}
