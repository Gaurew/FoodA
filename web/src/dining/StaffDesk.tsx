import { EstimateControl } from './EstimateControl'
import { OrderReviews } from './OrderReviews'
import { type DemoOrder, type DemoPayment, type LineItem, money, stages, OrderStage, minute, type OrderReviewTarget, type SharedDishReview } from './order'

interface StaffDeskProps {
  signedIn: boolean
  table: string
  firstTable: string
  orders: DemoOrder[]
  now: number
  reviewTargets: OrderReviewTarget[]
  reviews: Record<string, SharedDishReview>
  lineItems: (lines: DemoOrder['lines'], notes: DemoOrder['notes']) => LineItem[]
  called: boolean
  requestedBill: boolean
  billSent: boolean
  payment: DemoPayment
  onSendPaymentStaff: () => void
  onSendBill: () => void
  paid: boolean
  bill: number
  onSignIn: () => void
  onOpenVisit: () => void
  onPreviewGuest: () => void
  onUpdateOrder: (index: number, update: Partial<DemoOrder>) => void
  onHandleStaffCall: () => void
  onSettleBill: () => void
}

export function StaffDesk({
  signedIn, table, firstTable, orders, lineItems, now, reviewTargets, reviews, called, requestedBill, paid, bill,
  onSignIn, onOpenVisit, onPreviewGuest, onUpdateOrder, onHandleStaffCall, onSettleBill, billSent, payment, onSendPaymentStaff, onSendBill,
}: StaffDeskProps) {
  return <section className="fooda-panel">
    <h1>Service desk</h1>
    {!signedIn ? <button onClick={onSignIn}>Enter demo staff view</button> : <>
      <div className="fooda-row">
        <h2>{table || 'Open a table visit'}</h2>
        {(!table || paid) && <button onClick={onOpenVisit}>{paid ? 'Open fresh visit' : 'Open ' + firstTable}</button>}
      </div>
      {table && <>
        <button className="fooda-secondary" onClick={onPreviewGuest}>Preview guest QR entry</button>
        {orders.length === 0 && <p>Waiting for an order.</p>}
        {orders.map((order, index) => <article className="fooda-ticket" key={index}>
          <div className="fooda-row"><h3>Order {index + 1}</h3><strong>{stages[order.stage]}</strong></div>
          {lineItems(order.lines, order.notes).map(line => <div key={line.key}>
            <p>{line.qty} × {line.name}</p>
            {line.note && <p className="fooda-fit">Awaiting staff confirmation: {line.note}</p>}
          </div>)}
          <p>{order.stage === OrderStage.Served
            ? `Served after ${Math.max(0, Math.floor((order.stageAt - order.placedAt) / minute))} min`
            : `${Math.max(0, Math.floor((now - order.placedAt) / minute))} min since order · ${Math.max(0, Math.floor((now - order.stageAt) / minute))} min in this status`}</p>
          <OrderReviews targets={reviewTargets.filter(target => target.orderIndex === index)} reviews={reviews} />
          {order.stage < OrderStage.Served && <div className="fooda-row fooda-staff-task">
            <EstimateControl order={order} now={now} onSave={eta => onUpdateOrder(index, { eta })} />
            <button onClick={() => onUpdateOrder(index, { stage: order.stage + 1 })}>
              {['Acknowledge order', 'Mark preparing', 'Mark served'][order.stage]}
            </button>
          </div>}
        </article>)}
        {(called || requestedBill) && <section className="fooda-staff-tasks" aria-label="Table tasks">
          <h2>Table tasks</h2>
          {called && <div className="fooda-row fooda-staff-task">
            <strong>Staff requested</strong><button onClick={onHandleStaffCall}>Send staff</button>
          </div>}
          {requestedBill && <div className="fooda-row fooda-staff-task">
            <strong>{paid ? 'Bill settled' : billSent ? 'Bill sent' : 'Bill requested'} · {money(bill)}</strong>
            {!billSent && <button onClick={onSendBill}>Send bill</button>}
          </div>}
          {payment === 'staff-requested' && !paid && <div className="fooda-row fooda-staff-task">
            <strong>Table payment · Staff requested</strong><button onClick={onSendPaymentStaff}>Send payment staff</button>
          </div>}
          {payment === 'staff-sent' && !paid && <p className="fooda-staff-task">Staff sent for table payment</p>}
          {payment === 'digital-pending' && !paid && <div className="fooda-row fooda-staff-task">
            <strong>Demo digital payment submitted</strong><button onClick={onSettleBill}>Confirm payment received</button>
          </div>}
        </section>}
      </>}
    </>}
  </section>
}
