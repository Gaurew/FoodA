import { OrderTracker } from './OrderTracker'
import { OrderReviews } from './OrderReviews'
import { type DemoOrder, type LineItem, money, type OrderReviewTarget, type SharedDishReview } from './order'

interface OrderStatusProps {
  orders: DemoOrder[]
  now: number
  reviewTargets: OrderReviewTarget[]
  reviews: Record<string, SharedDishReview>
  lineItems: (lines: DemoOrder['lines'], notes: DemoOrder['notes']) => LineItem[]
  paid: boolean
  called: boolean
  requestedBill: boolean
  canRequestBill: boolean
  staffSent: boolean
  billSent: boolean
  onPayment: () => void
  bill: number
  onReview: () => void
  onAddOrder: () => void
  onCallStaff: () => void
  onRequestBill: () => void
}

export function OrderStatus({
  orders, lineItems, now, reviewTargets, reviews, paid, called, requestedBill, canRequestBill, bill,
  onReview, onAddOrder, onCallStaff, onRequestBill, staffSent, billSent, onPayment,
}: OrderStatusProps) {
  return <section className="fooda-panel fooda-orders">
  <h1>Your table orders</h1>
  {orders.map((order, index) => <article className="fooda-ticket" key={index}>
    <h2>Order {index + 1}</h2>
    <OrderTracker order={order} now={now} />
    {lineItems(order.lines, order.notes).map(line => <div key={line.key}>
            <p>{line.qty} × {line.name}</p>
            {line.note && <p className="fooda-fit">Awaiting staff confirmation: {line.note}</p>}
          </div>)}
    <OrderReviews targets={reviewTargets.filter(target => target.orderIndex === index)} reviews={reviews} />
  </article>)}
  <div className="fooda-order-actions">{paid ? <div className="fooda-row"><strong>Bill settled · {money(bill)}</strong><button onClick={onReview}>Leave a review</button></div>
    : <div className="fooda-controls">
      {!billSent && <button className="fooda-secondary fooda-add-order" onClick={onAddOrder}>Add another order</button>}
      <button className="fooda-secondary" disabled={called} onClick={onCallStaff}>{called ? 'Staff requested' : staffSent ? 'Staff sent · Call again' : 'Call staff'}</button>
      {billSent ? <button onClick={onPayment}>View bill and pay</button> : <button disabled={!canRequestBill || requestedBill} onClick={onRequestBill}>{requestedBill ? 'Bill requested · ' + money(bill) : 'Request bill'}</button>}
    </div>}
    {!paid && !billSent && !canRequestBill && <p>You can request the bill once all orders are served.</p>}
  </div>
</section>
}
