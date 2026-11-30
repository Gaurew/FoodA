import type { Catalog } from '../catalog'
import { Button } from '../components/ui/button'
import { canOrder, dishPhoto, type Dish } from './menuPresentation'
import type { SharedDishReview } from './order'
import { money } from './order'

interface DishCardProps {
  dish: Dish
  sample?: Catalog['sample_feedback'][number]
  review?: SharedDishReview
  orderingBlocked: boolean
  quantity: number
  onQuantity: (delta: number) => void
}

export function DishCard({ dish, sample, review, orderingBlocked, quantity, onQuantity }: DishCardProps) {
  const photo = dishPhoto(dish)
  return <article className="fooda-dish">
    {photo && <img src={photo} alt={dish.name + ' · illustrative photo'} loading="lazy" />}
    <div className="fooda-dish-body">
      <div className="fooda-row dish-heading"><h3>{dish.name}</h3><span>{dish.price_rupees === null ? 'Ask staff' : money(Number(dish.price_rupees))}</span></div>
      {(dish.description || dish.ingredients.length > 0) && <p>{dish.description || dish.ingredients.join(', ')}</p>}
      <small>{[dish.available === false ? 'Sold out' : dish.portion, photo && 'Illustrative photo'].filter(Boolean).join(' · ')}</small>
      {!!dish.modifiers.length && <details className="dish-options">
        <summary>Menu options</summary>
        <ul>{dish.modifiers.map(choice => <li key={choice.id}>{choice.label} {Number(choice.price_rupees) ? '+' + money(Number(choice.price_rupees)) : '· Included'}</li>)}</ul>
      </details>}
      {review ? <details className="fooda-quote"><summary>{review.author ?? 'One diner’s feedback'}</summary><p>“{review.text}”</p></details>
        : sample && <details className="fooda-quote"><summary>Sample diner comment</summary><p>“{sample.text}”</p></details>}
      {canOrder(dish) && quantity > 0 ? <div className="fooda-controls fooda-added">
        <Button variant="outline" size="icon" aria-label={'Remove one ' + dish.name} onClick={() => onQuantity(-1)}>−</Button>
        <span role="status">Added · {quantity}</span>
        <Button variant="outline" size="icon" disabled={orderingBlocked} aria-label={'Add one ' + dish.name} onClick={() => onQuantity(1)}>+</Button>
      </div> : <Button variant="outline" disabled={!canOrder(dish) || orderingBlocked} aria-label={canOrder(dish) ? 'Add ' + dish.name + ' to cart' : undefined} onClick={() => onQuantity(1)}>
        {dish.available === false ? 'Sold out' : dish.price_rupees === null ? 'Ask staff' : 'Add to cart'}
      </Button>}
    </div>
  </article>
}
