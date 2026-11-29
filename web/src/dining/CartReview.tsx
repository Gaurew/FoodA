import { useState } from 'react'
import { type LineItem, money } from './order'

interface CartReviewProps {
  lines: LineItem[]
  total: number
  blocked: boolean
  onQuantity: (key: string, delta: number) => void
  onEdit: (key: string, text: string) => void
  onRefine: () => void
  onPlace: () => void
}

export function CartReview({ lines, total, blocked, onQuantity, onEdit, onRefine, onPlace }: CartReviewProps) {
  const [editing, setEditing] = useState('')
  const [draft, setDraft] = useState('')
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
      {line.note && <p className="fooda-fit">Awaiting staff confirmation: {line.note}</p>}
      {editing === line.key ? <form className="fooda-note-form" onSubmit={event => {
        event.preventDefault()
        onEdit(line.key, draft.trim())
        setEditing('')
      }}>
        <label>Request for {line.name}
          <textarea autoFocus value={draft} maxLength={280} rows={2}
            placeholder="e.g. Make one bowl mild" onChange={event => setDraft(event.target.value)} />
        </label>
        <small>Type or use your Wispr Flow shortcut or keyboard.</small>
        <div className="fooda-controls">
          <button type="submit">Save edit</button>
          <button type="button" className="fooda-secondary" onClick={() => setEditing('')}>Cancel</button>
        </div>
      </form> : <button className="fooda-secondary" onClick={() => {
        setDraft(line.note ?? '')
        setEditing(line.key)
      }}><span aria-hidden="true">🎙</span> Voice edit <span className="fooda-sr">for {line.name}</span></button>}
    </div>)}
    <button className="fooda-secondary" onClick={onRefine}>Refine or add dishes</button>
    {blocked && <p role="alert">Ask staff to verify your dietary requirement before ordering.</p>}
    <div className="fooda-row fooda-checkout">
      <strong>Total {money(total)}</strong>
      <button disabled={!lines.length || blocked || lines.some(line => line.key === editing)} onClick={onPlace}>Place order</button>
    </div>
  </section>
}
