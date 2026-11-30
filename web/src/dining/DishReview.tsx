import { useRef, useState } from 'react'
import { dishPhoto } from './menuPresentation'
import { VoiceWave } from './VoiceWave'
import { money, type SharedDishReview, type OrderReviewTarget } from './order'

interface DishReviewProps {
  dishes: OrderReviewTarget[]
  bill: number
  reviews: Record<string, SharedDishReview>
  onShare: (dishId: string, review: SharedDishReview) => void
  onTranscript: (context: string, text: string) => void
  onDone: () => void
}

export function DishReview({ dishes, bill, reviews, onShare, onTranscript, onDone }: DishReviewProps) {
  const [selected, setSelected] = useState(dishes[0]?.key ?? '')
  return <section className="fooda-panel">
    <p role="status">Bill settled · {money(bill)}</p>
    <h1>How was your dish?</h1>
    <div className="fooda-review-grid" aria-label="Dishes you ordered">
      {dishes.map(({ key, orderIndex, dish }) => <button key={key} className="fooda-review-dish" aria-pressed={selected === key}
        onClick={() => setSelected(key)}>
        {dishPhoto(dish) && <img src={dishPhoto(dish)} alt="" />}
        <span>{dish.name}<small>Order {orderIndex + 1}</small>{reviews[key] && <small>Review shared</small>}</span>
      </button>)}
    </div>
    {selected && !reviews[selected] && <ReviewComposer key={selected}
      dish={dishes.find(target => target.key === selected)?.dish.name ?? ''}
      onTranscript={onTranscript} onShare={review => onShare(selected, review)} />}
    {selected && reviews[selected] && <p role="status">Review shared for this dish.</p>}
    <button className="fooda-secondary" onClick={onDone}>{Object.keys(reviews).length ? 'Done' : 'Skip review'}</button>
  </section>
}

function ReviewComposer({ dish, onShare, onTranscript }: {
  dish: string
  onShare: (review: SharedDishReview) => void
  onTranscript: (context: string, text: string) => void
}) {
  const [ready, setReady] = useState(false)
  const [showEditor, setShowEditor] = useState(false)
  const [reorder, setReorder] = useState<SharedDishReview['reorder']>()
  const [text, setText] = useState('')
  const [anonymous, setAnonymous] = useState(false)
  const [author, setAuthor] = useState('')
  const input = useRef<HTMLTextAreaElement>(null)
  const validAuthor = Boolean(author.trim()) && !author.includes('@') && !/^\+?[\d\s().-]+$/.test(author.trim())

  return <form onSubmit={event => {
    event.preventDefault()
    if (!text.trim() || (!anonymous && !validAuthor)) return
    onTranscript('Review · ' + dish, text)
    onShare({ text: text.trim(), author: anonymous ? undefined : author.trim(), reorder })
  }}>
    <div className="fooda-voice fooda-review-voice" data-demo-active={ready}>
      <div className="fooda-voice-prompt">
        <h2>Review {dish}</h2>
        <button type="button" className="fooda-mic" aria-label={ready ? 'End review dictation' : 'Dictate review'} aria-pressed={ready} onClick={() => {
          if (ready) onTranscript('Review · ' + dish, text)
          setShowEditor(true)
          setReady(!ready)
          if (!ready) input.current?.focus()
        }}><VoiceWave /></button>
        <p role="status">{ready ? 'Ready for device dictation' : showEditor ? 'Edit your review or dictate again' : 'Tap to dictate your review'}</p>
      </div>
      <div className="fooda-voice-input">
        {showEditor ? <label>Your review
          <textarea ref={input} autoFocus rows={3} maxLength={280} value={text}
            onChange={event => setText(event.target.value)} aria-describedby="review-dictation-help" />
          <small id="review-dictation-help">Use Wispr Flow or your keyboard’s microphone, or type here.</small>
        </label> : <button type="button" className="fooda-secondary" onClick={() => setShowEditor(true)}>Type instead</button>}
      </div>
    </div>
    <label className="fooda-consent">
      <input type="checkbox" checked={anonymous} onChange={event => setAnonymous(event.target.checked)} />
      Share anonymously
    </label>
    {!anonymous && <label>Public display name or nickname
      <input type="text" maxLength={40} value={author} onChange={event => setAuthor(event.target.value)}
        aria-describedby="review-name-help" />
      <small id="review-name-help">Future diners will see this name. Use a nickname instead of an email or phone number.</small>
    </label>}
    <fieldset className="fooda-reorder">
      <legend>Would you order it again? <small>Optional</small></legend>
      <div className="fooda-controls">
        {(['yes', 'maybe', 'no'] as const).map(choice => <label key={choice}>
          <input type="radio" name="reorder" checked={reorder === choice} onChange={() => setReorder(choice)} />
          {choice === 'yes' ? 'Yes' : choice === 'maybe' ? 'Maybe' : 'No'}
        </label>)}
      </div>
    </fieldset>
    <button type="submit" disabled={!text.trim() || (!anonymous && !validAuthor)}>Share review</button>
  </form>
}
