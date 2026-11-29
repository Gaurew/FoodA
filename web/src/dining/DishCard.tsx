import type { Catalog } from '../catalog'
import type { SharedDishReview } from './order'
import { money } from './order'

export type Dish = Catalog['items'][number]
export const dishPhoto = (dish: Dish) => '/dishes/' + dish.id + '.jpg'

interface DishCardProps {
  dish: Dish
  reason?: string
  sample?: Catalog['sample_feedback'][number]
  review?: SharedDishReview
  orderingBlocked: boolean
  quantity: number
  onQuantity: (delta: number) => void
}

export function DishCard({ dish, reason, sample, review, orderingBlocked, quantity, onQuantity }: DishCardProps) {
  return <article className="fooda-dish" key={dish.id}>
    <img src={dishPhoto(dish)} alt={dish.name + ' · illustrative photo'} />
    <div className="fooda-dish-body">
      <div className="fooda-row"><h2>{dish.name}</h2><strong>{money(Number(dish.price_rupees))}</strong></div>
      <p>{dish.description}</p>
      {reason && <p className="fooda-fit"><strong>Why it fits</strong> {reason}</p>}
      <small>{dish.available ? dish.portion : 'Sold out'} · Illustrative photo</small>
      {review ? <details className="fooda-quote"><summary>◉ {review.author ?? 'One diner’s feedback'}</summary><p>“{review.text}”</p></details>
        : sample && <details className="fooda-quote"><summary>◉ Sample diner comment</summary><p>“{sample.text}”</p></details>}
      {dish.available && quantity > 0 ? <div className="fooda-controls fooda-added">
        <button aria-label={'Remove one ' + dish.name} onClick={() => onQuantity(-1)}>−</button>
        <span role="status">Added · {quantity}</span>
        <button disabled={orderingBlocked} aria-label={'Add one ' + dish.name} onClick={() => onQuantity(1)}>+</button>
      </div> : <button disabled={!dish.available || orderingBlocked} onClick={() => onQuantity(1)}>
        {dish.available ? 'Add to cart' : 'Sold out'}
      </button>}
    </div>
  </article>
}
