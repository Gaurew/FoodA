import { type DemoOrder, OrderStage, preparationMessage } from './order'

const titles = ['Order sent', 'Order acknowledged', 'Your order is being prepared', 'Your order is served']
const descriptions = ['Waiting for staff to acknowledge it.', 'Staff have received your order.', '', 'Enjoy your meal!']
const icons = ['↗', '✓', '♨', '✦']

export function OrderTracker({ order, now }: { order: DemoOrder; now: number }) {
  // The preparing message already includes the status, so the heading owns that phrase.
  const description = order.stage === OrderStage.Preparing
    ? preparationMessage(order, now)?.replace(/^Your order is (?:still )?being prepared\.\s*/, '')
    : descriptions[order.stage]

  return <div className="fooda-tracker" data-stage={order.stage}>
    <div className="fooda-tracker-icon" key={order.stage} aria-hidden="true">{icons[order.stage]}</div>
    <div className="fooda-tracker-copy">
      <h3>{titles[order.stage]}</h3>
      {description && <p>{description}</p>}
      <div className="fooda-progress" role="progressbar" aria-label="Order progress"
        aria-valuemin={1} aria-valuemax={4} aria-valuenow={order.stage + 1} aria-valuetext={titles[order.stage]}>
        {titles.map((title, index) => <span key={title} data-complete={index <= order.stage} />)}
      </div>
    </div>
  </div>
}
