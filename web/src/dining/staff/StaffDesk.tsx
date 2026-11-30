import { EstimateControl } from '../EstimateControl'
import { OrderReviews } from '../OrderReviews'
import { type DemoOrder, type DemoPayment, type OrderTicket, money, stages, OrderStage, minute, type SharedDishReview } from '../order'

interface StaffDeskProps {
  signedIn: boolean
  table: string
  firstTable: string
  tickets: OrderTicket[]
  now: number
  reviews: Record<string, SharedDishReview>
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
  onDinerView: () => void
  onUpdateOrder: (index: number, update: Partial<DemoOrder>) => void
  onHandleStaffCall: () => void
  onSettleBill: () => void
}

export function StaffDesk({
  signedIn, table, firstTable, tickets, now, reviews, called, requestedBill, paid, bill,
  onSignIn, onOpenVisit, onPreviewGuest, onDinerView, onUpdateOrder, onHandleStaffCall, onSettleBill, billSent, payment, onSendPaymentStaff, onSendBill,
}: StaffDeskProps) {
  const hasTasks = called || requestedBill

  return <section className="fooda-panel">
    <div className="fooda-row staff-desk-heading">
      <h1>Service desk</h1>
      <button className="fooda-secondary" onClick={onDinerView}>Diner view</button>
    </div>
    {!signedIn ? <button onClick={onSignIn}>Enter staff preview</button> : <>
      <div className="fooda-row">
        <h2>{table || 'Open a table visit'}</h2>
        {(!table || paid) && <button onClick={onOpenVisit}>{paid ? 'Open fresh visit' : 'Open ' + firstTable}</button>}
      </div>
      {table && <>
        <button className="fooda-secondary" onClick={onPreviewGuest}>Preview guest QR entry</button>
        <nav className="staff-desk-nav" aria-label="Service desk navigation">
          <a href="#staff-orders">Orders</a>
          {hasTasks && <a href="#staff-table-tasks">Table tasks</a>}
        </nav>
        <section aria-labelledby="staff-orders">
          <h2 id="staff-orders" tabIndex={-1}>Orders</h2>
          {tickets.length === 0 && <p>Waiting for an order.</p>}
          {tickets.map(({ order, lines, reviewTargets }, index) => <article className="fooda-ticket" key={index}>
            <div className="fooda-row"><h3>Order {index + 1}</h3><span className="fooda-ticket-stage">{stages[order.stage]}</span></div>
            {lines.map(line => <div key={line.key}>
              <p>{line.qty} × {line.name}</p>
              {line.note && <p className="fooda-fit">Awaiting staff confirmation: {line.note}</p>}
            </div>)}
            <p>{order.stage === OrderStage.Served
              ? `Served after ${Math.max(0, Math.floor((order.stageAt - order.placedAt) / minute))} min`
              : `${Math.max(0, Math.floor((now - order.placedAt) / minute))} min since order · ${Math.max(0, Math.floor((now - order.stageAt) / minute))} min in this status`}</p>
            {order.request && <p className="fooda-fit">Additional request: {order.request} · Awaiting staff confirmation</p>}
            <OrderReviews targets={reviewTargets} reviews={reviews} />
            {order.stage < OrderStage.Served && <div className="fooda-row fooda-staff-task">
              <EstimateControl order={order} now={now} onSave={eta => onUpdateOrder(index, { eta })} />
              <button onClick={() => onUpdateOrder(index, { stage: order.stage + 1 })}>
                {['Acknowledge order', 'Mark preparing', 'Mark served'][order.stage]}
              </button>
            </div>}
          </article>)}
        </section>
        {hasTasks && <section className="fooda-staff-tasks" aria-labelledby="staff-table-tasks">
          <h2 id="staff-table-tasks" tabIndex={-1}>Table tasks</h2>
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
            <strong>Simulated payment submitted</strong><button onClick={onSettleBill}>Confirm payment received</button>
          </div>}
        </section>}
      </>}
    </>}
  </section>
}
