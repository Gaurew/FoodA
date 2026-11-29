import { type DemoPayment, type LineItem, money } from './order'

export function PaymentPanel({ lines, total, payment, onCash, onDemoPay, onStaffPaid }: {
  lines: LineItem[]
  total: number
  payment: DemoPayment
  onStaffPaid: () => void
  onCash: () => void
  onDemoPay: () => void
}) {
  return <section className="fooda-panel">
    <h1>Your bill</h1>
    {lines.map((line, index) => <div className="fooda-row" key={index}>
      <span>{line.qty} × {line.name}</span><span>{money(line.price * line.qty)}</span>
    </div>)}
    <div className="fooda-row fooda-cart-line"><strong>Total</strong><strong>{money(total)}</strong></div>
    {payment === 'staff-requested' && <p role="status">Staff have been requested for payment at your table.</p>}
    {payment === 'staff-sent' && <div>
      <p role="status">Your server is on the way. Once you’ve paid at the table, confirm below.</p>
      <button onClick={onStaffPaid}>I’ve paid with staff</button>
    </div>}
    {payment === 'digital-pending' && <p role="status">Demo payment submitted. Waiting for staff confirmation.</p>}
    {payment === 'choose' && <div className="fooda-controls">
      <button onClick={onDemoPay}>Simulate payment</button>
      <button className="fooda-secondary" onClick={onCash}>Pay with staff</button>
    </div>}
    <small>Demo checkout. No money is collected.</small>
  </section>
}
