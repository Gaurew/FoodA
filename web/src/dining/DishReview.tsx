import { useEffect, useRef, useState } from 'react'
import { dishPhoto } from './menuPresentation'
import { Mic, MicOff } from 'lucide-react'
import { voiceRequest } from './voice/voiceApi'
import { useDictation } from './voice/useDictation'
import type { SharedDishReview, OrderReviewTarget } from './order'

interface DishReviewProps {
  hosted: boolean
  dishes: OrderReviewTarget[]
  billStatus: string
  onViewBill?: () => void
  reviews: Record<string, SharedDishReview>
  onShare: (dishId: string, review: SharedDishReview) => void
  onTranscript: (context: string, text: string) => void
  onDone: () => void
}

export function DishReview({ hosted, dishes, billStatus, onViewBill, reviews, onShare, onTranscript, onDone }: DishReviewProps) {
  const [selected, setSelected] = useState('')
  const selectedDish = dishes.find(target => target.key === selected)
  const shared = dishes.some(target => reviews[target.key])
  return <section className="fooda-panel">
    <p role="status">{billStatus}</p>
    <h1>How was your meal?</h1>
    <p>Tell Chulbuly how your meal was. Choose a dish below to describe your experience.</p>
    {dishes.length > 0 && <div className="fooda-review-grid" role="group" aria-label="Dishes you ordered">
      {dishes.map(({ key, orderIndex, dish }) => <button key={key} className="fooda-review-dish" aria-pressed={selected === key}
        onClick={() => setSelected(key)}>
        {dishPhoto(dish) && <img src={dishPhoto(dish)} alt="" />}
        <span>{dish.name}<small>Order {orderIndex + 1}</small>{reviews[key] && <small>Review shared</small>}</span>
      </button>)}
    </div>}
    {selectedDish && <ReviewComposer key={selected}
      hosted={hosted} dish={selectedDish.dish.name} itemId={selectedDish.dish.id} shared={Boolean(reviews[selected])}
      onTranscript={onTranscript} onShare={review => onShare(selected, review)} />}
    <div className="fooda-controls">
      {onViewBill && <button className="fooda-secondary" onClick={onViewBill}>Pay the bill</button>}
      <button className="fooda-secondary" onClick={onDone}>{shared ? 'Done' : 'Skip review'}</button>
    </div>
  </section>
}

function ReviewComposer({ hosted, dish, itemId, shared, onShare, onTranscript }: {
  hosted: boolean
  dish: string
  itemId: string
  shared: boolean
  onShare: (review: SharedDishReview) => void
  onTranscript: (context: string, text: string) => void
}) {
  const [reorder, setReorder] = useState<SharedDishReview['reorder']>()
  const [text, setText] = useState('')
  const [anonymous, setAnonymous] = useState(false)
  const [author, setAuthor] = useState('')
  const [message, setMessage] = useState('')
  const [drafting, setDrafting] = useState(false)
  const conversation = useRef<AbortController | null>(null)
  const language = useRef('')
  const asked = useRef(false)

  useEffect(() => () => conversation.current?.abort(), [])

  function beginTurn() {
    conversation.current?.abort()
    const controller = new AbortController()
    conversation.current = controller
    return controller.signal
  }

  async function reviewTurn(phase: 'prompt' | 'draft' | 'thanks', signal: AbortSignal, transcript = '') {
    const result = await voiceRequest<{ text: string; draft: string | null; audio: string | null }>(
      'review', { phase, item_id: itemId, transcript, language: language.current }, signal,
    )
    if (signal.aborted) return
    setMessage(result.text)
    if (result.draft) setText(result.draft)
    if (!result.audio) return
    const audio = new Audio('data:audio/wav;base64,' + result.audio)
    await new Promise<void>(resolve => {
      const finish = () => {
        signal.removeEventListener('abort', cancel)
        resolve()
      }
      const cancel = () => { audio.pause(); finish() }
      signal.addEventListener('abort', cancel, { once: true })
      audio.onended = finish
      audio.onerror = finish
      void audio.play().catch(finish)
    })
  }

  const { status, recording, dictate } = useDictation((transcript, detectedLanguage) => {
    language.current = detectedLanguage
    const signal = beginTurn()
    setDrafting(true)
    const combined = [text.trim(), transcript].filter(Boolean).join(' ').slice(0, 600)
    void reviewTurn('draft', signal, combined).catch(() => {
      if (!signal.aborted) {
        setText(combined.slice(0, 280))
        setMessage('Your words are in the review field. You can edit them before sharing.')
      }
    }).finally(() => { if (!signal.aborted) setDrafting(false) })
  })

  function startFeedback() {
    if (recording) {
      void dictate()
      return
    }
    beginTurn()
    void dictate(async signal => {
      if (asked.current) return
      try {
        await reviewTurn('prompt', signal)
        if (!signal.aborted) asked.current = true
      } catch {
        if (!signal.aborted) setMessage(`What did you enjoy about ${dish}?`)
      }
    })
  }
  const validAuthor = Boolean(author.trim()) && !author.includes('@') && !/^\+?[\d\s().-]+$/.test(author.trim())

  if (shared) return <p role="status">Thank you for sharing your review.</p>

  return <form onSubmit={event => {
    event.preventDefault()
    if (drafting || recording || !text.trim() || (!anonymous && !validAuthor)) return
    onTranscript('Review · ' + dish, text)
    onShare({ text: text.trim(), author: anonymous ? undefined : author.trim(), reorder })
    if (hosted) void reviewTurn('thanks', beginTurn()).catch(() => undefined)
  }}>
    <div className="fooda-voice fooda-review-voice" data-demo-active={recording}>
      <div className="fooda-voice-prompt">
        <h2>Review {dish}</h2>
        {hosted && <button type="button" className="fooda-mic"
          aria-label={recording ? 'Turn review microphone off' : 'Turn review microphone on'}
          aria-pressed={recording} disabled={drafting} onClick={startFeedback}>
          {recording ? <Mic aria-hidden="true" /> : <MicOff aria-hidden="true" />}
        </button>}
        {message && <p>{message}</p>}
        {(drafting || status) && <p role="status">{drafting ? 'Drafting your review…' : status}</p>}
      </div>
      <div className="fooda-voice-input">
        <label>Your review
          <textarea disabled={drafting} rows={3} maxLength={280} value={text} placeholder="What did you enjoy? What could be better?"
            onChange={event => setText(event.target.value)} />
        </label>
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
    <button type="submit" disabled={drafting || recording || !text.trim() || (!anonymous && !validAuthor)}>Share review</button>
  </form>
}
