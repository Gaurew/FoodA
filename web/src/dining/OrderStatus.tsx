import { OrderTracker } from './OrderTracker'
import { OrderReviews } from './OrderReviews'
import { type OrderTicket, money, type SharedDishReview } from './order'

interface OrderStatusProps {
  tickets: OrderTicket[]
  now: number
  reviews: Record<string, SharedDishReview>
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
  tickets, now, reviews, paid, called, requestedBill, canRequestBill, bill,
  onReview, onAddOrder, onCallStaff, onRequestBill, staffSent, billSent, onPayment,
}: OrderStatusProps) {
  return <section className="fooda-panel fooda-orders">
  <h1>Your table orders</h1>
  {!tickets.length && <p>Orders you place at this table will appear here.</p>}
  {tickets.map(({ order, lines, reviewTargets }, index) => <article className="fooda-ticket" key={index}>
    <h2>Order {index + 1}</h2>
    <OrderTracker order={order} now={now} />
    {lines.map(line => <div key={line.key}>
            <p>{line.qty} × {line.name}</p>
            {line.note && <p className="fooda-fit">Awaiting staff confirmation: {line.note}</p>}
          </div>)}
    {order.request && <p className="fooda-fit">Additional request: {order.request} · Awaiting staff confirmation</p>}
          <OrderReviews targets={reviewTargets} reviews={reviews} />
  </article>)}
  <div className="fooda-order-actions">{paid ? <div className="fooda-row"><strong>Bill settled · {money(bill)}</strong><button onClick={onReview}>Leave a review</button></div>
    : <div className="fooda-controls">
      {!billSent && !requestedBill && <button className="fooda-secondary fooda-add-order" onClick={onAddOrder}>{tickets.length ? 'Add another order' : 'Browse menu'}</button>}
      <button className="fooda-secondary" disabled={called} onClick={onCallStaff}>{called ? 'Staff requested' : staffSent ? 'Staff sent · Call again' : 'Call staff'}</button>
      {billSent ? <button onClick={onPayment}>View bill and pay</button> : requestedBill ? <p role="status">Bill requested</p>
        : tickets.length > 0 && <button disabled={!canRequestBill} onClick={onRequestBill}>Get the bill</button>}
      {requestedBill && <button className="fooda-secondary" onClick={onReview}>Leave a review</button>}
    </div>}
    {tickets.length > 0 && !paid && !billSent && !canRequestBill && <p>You can request the bill once all orders are served.</p>}
  </div>
</section>
}
