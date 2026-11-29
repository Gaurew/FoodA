import type { OrderReviewTarget, SharedDishReview } from './order'

export function OrderReviews({ targets, reviews }: {
  targets: OrderReviewTarget[]
  reviews: Record<string, SharedDishReview>
}) {
  const shared = targets.filter(target => reviews[target.key])
  if (!shared.length) return null
  return <section className="fooda-order-reviews" aria-label="Dish reviews">
    <h3>Dish reviews</h3>
    {shared.map(({ key, dish }) => {
      const review = reviews[key]
      return <div className="fooda-fit" key={key}>
        <strong>{dish.name}</strong>
        <p>“{review.text}”</p>
        <small>{review.author ?? 'Anonymous diner'}{review.reorder && ` · Order again: ${review.reorder}`}</small>
      </div>
    })}
  </section>
}
