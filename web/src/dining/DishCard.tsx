import { Button } from '../components/ui/button'
import { canOrder, dishPhoto, dishPhotoCredit, type Dish } from './menuPresentation'
import type { SharedDishReview } from './order'
import { money } from './order'

interface DishCardProps {
  dish: Dish
  showPhoto?: boolean
  review?: SharedDishReview
  orderingBlocked: boolean
  quantity: number
  onQuantity: (delta: number) => void
}

export function DishCard({ dish, showPhoto = true, review, orderingBlocked, quantity, onQuantity }: DishCardProps) {
  const photo = showPhoto ? dishPhoto(dish) : undefined
  const credit = photo ? dishPhotoCredit(dish) : undefined
  const ingredients = dish.ingredients.join(', ')
  return <article className="fooda-dish" data-photo={Boolean(photo)}>
    {photo && <img src={photo} alt="" loading="lazy" />}
    <div className="fooda-dish-body">
      <div className="fooda-row dish-heading"><h3>{dish.name}</h3>{dish.price_rupees !== null && <span>{money(Number(dish.price_rupees))}</span>}</div>
      {dish.description && <p>{dish.description}</p>}
      {!dish.description && ingredients && <p>Listed ingredients: {ingredients}</p>}
      <small>
        {dish.portion}
        {dish.portion && credit && ' · '}
        {credit && <a className="dish-photo-credit" href={credit} target="_blank" rel="noopener">Photo credits</a>}
      </small>
      {((dish.description && ingredients) || dish.modifiers.length > 0) && <details className="dish-options">
        <summary>{dish.description && ingredients ? 'Menu details' : 'Menu options'}</summary>
        {dish.description && ingredients && <p>Listed ingredients: {ingredients}</p>}
        {dish.modifiers.length > 0 && <ul>{dish.modifiers.map(choice => <li key={choice.id}>{choice.label} {Number(choice.price_rupees) ? '+' + money(Number(choice.price_rupees)) : '· Included'}</li>)}</ul>}
      </details>}
      {review && <details className="fooda-quote"><summary>{review.author ?? 'One diner’s feedback'}</summary><p>“{review.text}”</p></details>}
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
