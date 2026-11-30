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
  return <article className="fooda-dish" data-photo={Boolean(photo)}>
    {photo && <img src={photo} alt="" loading="lazy" />}
    <div className="fooda-dish-body">
      <div className="fooda-row dish-heading"><h3>{dish.name}</h3>{dish.price_rupees !== null && <span>{money(Number(dish.price_rupees))}</span>}</div>
      {(dish.description || dish.ingredients.length > 0) && <p>{dish.description || dish.ingredients.join(', ')}</p>}
      <small>{[dish.portion, photo && 'Illustrative photo'].filter(Boolean).join(' · ')}</small>
      {!!dish.modifiers.length && <details className="dish-options">
        <summary>Menu options</summary>
        <ul>{dish.modifiers.map(choice => <li key={choice.id}>{choice.label} {Number(choice.price_rupees) ? '+' + money(Number(choice.price_rupees)) : '· Included'}</li>)}</ul>
      </details>}
      {review ? <details className="fooda-quote"><summary>{review.author ?? 'One diner’s feedback'}</summary><p>“{review.text}”</p></details>
        : sample && <details className="fooda-quote"><summary>Sample diner comment</summary><p>“{sample.text}”</p></details>}
      {canOrder(dish) && quantity > 0 ? <div className="fooda-controls fooda-added">
        <Button variant="outline" size="icon" aria-label={'Remove one ' + dish.name} onClick={() => onQuantity(-1)}>−</Button>
        <span role="status" aria-label={quantity + ' in cart'}>{quantity}</span>
        <Button variant="outline" size="icon" disabled={orderingBlocked} aria-label={'Add one ' + dish.name} onClick={() => onQuantity(1)}>+</Button>
      </div> : canOrder(dish) ? <Button variant="outline" disabled={orderingBlocked} aria-label={'Add ' + dish.name + ' to cart'} onClick={() => onQuantity(1)}>
        Add to cart
      </Button> : <small>{dish.available === false ? 'Sold out' : 'Ask staff for price'}</small>}
    </div>
  </article>
}
