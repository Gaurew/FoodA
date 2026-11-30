import { useState } from 'react'
import { ShoppingBag } from 'lucide-react'
import { Button } from '../../components/ui/button'
import { RequestEditor } from './RequestEditor'
import { type LineItem, money } from '../order'

interface CartReviewProps {
  lines: LineItem[]
  hosted: boolean
  request: string
  onRequest: (text: string) => void
  blocked: boolean
  onQuantity: (key: string, delta: number) => void
  onEdit: (key: string, text: string) => void
  onRefine: () => void
  onBrowse: () => void
  onStaffHelp: () => void
  onPlace: () => void
}

export function CartReview({ lines, hosted, request, onRequest, blocked, onQuantity, onEdit, onRefine, onBrowse, onStaffHelp, onPlace }: CartReviewProps) {
  const [editing, setEditing] = useState<string | null>(null)
  const staffHandoff = blocked && <div className="fooda-staff-handoff">
    <p role="alert">Ask staff to verify your dietary requirement before ordering.</p>
    <Button variant="outline" onClick={onStaffHelp}>Get staff help</Button>
  </div>

  if (!lines.length) return <section className="fooda-panel fooda-empty-cart">
    <ShoppingBag size={24} aria-hidden="true" />
    <h1>Your cart is empty</h1>
    {staffHandoff}
    <Button onClick={onBrowse}>Browse menu</Button>
  </section>

  return <section className="fooda-panel fooda-cart">
    <h1>Review your order</h1>
    {lines.map(line => <div className="fooda-cart-line" key={line.key}>
      <div className="fooda-row">
        <div><strong>{line.name}</strong><p>{money(line.price)} each</p></div>
        <div className="fooda-controls">
          <Button variant="outline" size="icon" aria-label={'Remove one ' + line.name} onClick={() => onQuantity(line.key, -1)}>−</Button>
          <span>{line.qty}</span>
          <Button variant="outline" size="icon" aria-label={'Add one ' + line.name} onClick={() => onQuantity(line.key, 1)}>+</Button>
        </div>
      </div>
      {line.note && <p className="fooda-fit">{line.note} · Awaiting staff confirmation</p>}
      {editing === line.key ? <RequestEditor label={'Request for ' + line.name} initial={line.note ?? ''} hosted={hosted}
        onSave={text => { onEdit(line.key, text); setEditing(null) }} onCancel={() => setEditing(null)} />
        : <Button variant="ghost" onClick={() => setEditing(line.key)}>
          {line.note ? 'Edit request' : 'Add a request'} <span className="fooda-sr">for {line.name}</span>
        </Button>}
    </div>)}
    <section className="fooda-cart-line" aria-label="Additional request">
      {request && <p className="fooda-fit">{request} · Awaiting staff confirmation</p>}
      {editing === '' ? <RequestEditor label="Additional request for this order" initial={request} hosted={hosted}
        onSave={text => { onRequest(text); setEditing(null) }} onCancel={() => setEditing(null)} />
        : <Button variant="outline" onClick={() => setEditing('')}>
          {request ? 'Edit additional request' : 'Add an additional request'}
        </Button>}
    </section>
    {staffHandoff}
    <div className="fooda-row fooda-checkout">
      <Button variant="outline" onClick={onRefine}>Ask Chulbuly</Button>
      <Button disabled={blocked || editing === '' || lines.some(line => line.key === editing)} onClick={onPlace}>Place order</Button>
    </div>
  </section>
}
