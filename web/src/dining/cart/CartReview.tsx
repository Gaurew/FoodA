import { useState } from 'react'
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
  onPlace: () => void
}

export function CartReview({ lines, hosted, request, onRequest, blocked, onQuantity, onEdit, onRefine, onPlace }: CartReviewProps) {
  const [editing, setEditing] = useState<string | null>(null)
  return <section className="fooda-panel fooda-cart">
    <h1>Review your order</h1>
    {!lines.length && <p>Your cart is empty.</p>}
    {lines.map(line => <div className="fooda-cart-line" key={line.key}>
      <div className="fooda-row">
        <div><strong>{line.name}</strong><p>{money(line.price)} each</p></div>
        <div className="fooda-controls">
          <button aria-label={'Remove one ' + line.name} onClick={() => onQuantity(line.key, -1)}>−</button>
          <span>{line.qty}</span>
          <button aria-label={'Add one ' + line.name} onClick={() => onQuantity(line.key, 1)}>+</button>
        </div>
      </div>
      {line.note && <p className="fooda-fit">{line.note} · Awaiting staff confirmation</p>}
      {editing === line.key ? <RequestEditor label={'Request for ' + line.name} initial={line.note ?? ''} hosted={hosted}
        onSave={text => { onEdit(line.key, text); setEditing(null) }} onCancel={() => setEditing(null)} />
        : <button className="fooda-secondary" onClick={() => setEditing(line.key)}>
          <span aria-hidden="true">🎙</span> Edit request <span className="fooda-sr">for {line.name}</span>
        </button>}
    </div>)}
    {!!lines.length && <section className="fooda-cart-line" aria-label="Additional request">
      {request && <p className="fooda-fit">{request} · Awaiting staff confirmation</p>}
      {editing === '' ? <RequestEditor label="Additional request for this order" initial={request} hosted={hosted}
        onSave={text => { onRequest(text); setEditing(null) }} onCancel={() => setEditing(null)} />
        : <button className="fooda-secondary" onClick={() => setEditing('')}>
          {request ? 'Edit additional request' : 'Add an additional request'}
        </button>}
    </section>}
    <button className="fooda-secondary" onClick={onRefine}>Refine or add dishes</button>
    {blocked && <p role="alert">Ask staff to verify your dietary requirement before ordering.</p>}
    <div className="fooda-row fooda-checkout">
      <Button disabled={!lines.length || blocked || editing === '' || lines.some(line => line.key === editing)} onClick={onPlace}>Place order</Button>
    </div>
  </section>
}
