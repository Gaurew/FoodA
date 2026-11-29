import { useState } from 'react'
import { type DemoOrder, OrderStage, remainingMinutes } from './order'

export function EstimateControl({ order, now, onSave }: {
  order: DemoOrder
  now: number
  onSave: (estimate: string) => void
}) {
  const [draft, setDraft] = useState(order.eta)
  const [editing, setEditing] = useState(!order.eta)
  const remaining = remainingMinutes(order, now)
  const expired = order.stage === OrderStage.Preparing && remaining !== undefined && remaining <= 0

  if (!editing) return <div className="fooda-controls">
    <span>{expired ? 'Estimate expired' : order.stage === OrderStage.Preparing
      ? `About ${remaining} min left` : `${order.eta} min estimate`}</span>
    <button className="fooda-secondary" onClick={() => setEditing(true)}>{expired ? 'Set new estimate' : 'Revise estimate'}</button>
  </div>

  return <form className="fooda-controls" onSubmit={event => {
    event.preventDefault()
    if (!Number.isInteger(Number(draft)) || Number(draft) < 1 || Number(draft) > 180) return
    onSave(draft)
    setEditing(false)
  }}>
    <label>Estimate in minutes
      <input type="number" required min="1" max="180" value={draft} onChange={event => setDraft(event.target.value)} />
    </label>
    <button type="submit" className="fooda-secondary">Save estimate</button>
    {order.eta && <button type="button" className="fooda-secondary" onClick={() => {
      setDraft(order.eta)
      setEditing(false)
    }}>Cancel</button>}
  </form>
}
