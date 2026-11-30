import { useEffect, useRef, useState, type ReactNode } from 'react'
import { ChevronDown, ShoppingBag, Square, Volume2 } from 'lucide-react'
import { Button } from '../../components/ui/button'
import { answerCraving } from '../craving'
import { transcribeRecording, voiceRequest, type CartEdit, type DraftLine, type SharedComment, type SpokenReply } from './voiceApi'
import type { Dish } from '../menuPresentation'
import { VoiceWave } from '../VoiceWave'
import { listenForTurns, type PlayInterruptibly } from './voiceCapture'

export type CravingTurn = {
  prompt: string
  reply: ReturnType<typeof answerCraving>
  language?: string
}

type VoiceState = 'idle' | 'greeting' | 'starting' | 'listening' | 'transcribing' | 'replying' | 'speaking'

export function CravingPanel({ menu, hosted, autoListen, audioContext, turns, onTurn, renderDish, samplePrompt,
  onDietaryConcern, onCartEdits, orderingBlocked, draft, submittedDishIds, sharedReviews, welcomePlayed, onWelcomePlayed, cartCount, onReviewCart }: {
  menu: Dish[]
  hosted: boolean
  autoListen: boolean
  audioContext: AudioContext | null
  turns: CravingTurn[]
  onTurn: (turn: CravingTurn) => void
  renderDish: (dish: Dish) => ReactNode
  samplePrompt: string
  onDietaryConcern: (prompt: string, staffCheck?: boolean) => void
  onCartEdits: (edits: CartEdit[]) => boolean
  orderingBlocked: boolean
  draft: DraftLine[]
  submittedDishIds: string[]
  sharedReviews: SharedComment[]
  welcomePlayed: boolean
  onWelcomePlayed: () => void
  cartCount: number
  onReviewCart: () => void
}) {
  const [intent, setIntent] = useState('')
  const [demoActive, setDemoActive] = useState(false)
  const [typing, setTyping] = useState(false)
  const [state, setState] = useState<VoiceState>('idle')
  const [notice, setNotice] = useState('')
  const [clip, setClip] = useState<string | null>(null)
  const [typedPending, setTypedPending] = useState(false)
  const conversation = useRef<AbortController | null>(null)
  const handleUtterance = useRef(receiveUtterance)
  useEffect(() => { handleUtterance.current = receiveUtterance })

  const playback = useRef<AudioBufferSourceNode | null>(null)
  const soundVersion = useRef(0)
  const lifetime = useRef<AbortController>(null)
  const applyEdits = useRef(onCartEdits)
  useEffect(() => { applyEdits.current = onCartEdits }, [onCartEdits])
  const lastAnswer = [...turns].reverse().find(turn => turn.reply.text)
  const latest = lastAnswer?.reply
  const voiceActive = state !== 'idle'
  const busy = voiceActive || typedPending

  function stopPlayback() {
    soundVersion.current++
    playback.current?.stop()
    playback.current = null
  }

  async function play(audio: string, onPlaybackStart?: () => void) {
    stopPlayback()
    const version = soundVersion.current
    try {
      if (!audioContext) throw new Error('Audio is unavailable')
      if (audioContext.state !== 'running') throw new Error('Playback needs a tap')
      const bytes = Uint8Array.from(atob(audio), character => character.charCodeAt(0))
      const buffer = await audioContext.decodeAudioData(bytes.buffer)
      if (version !== soundVersion.current) return
      const source = audioContext.createBufferSource()
      source.buffer = buffer
      source.connect(audioContext.destination)
      await new Promise<void>((resolve, reject) => {
        source.onended = () => {
          source.disconnect()
          if (playback.current === source) playback.current = null
          resolve()
        }
        try {
          source.start()
          playback.current = source
          onPlaybackStart?.()
        } catch (error) {
          source.disconnect()
          reject(error)
        }
      })
    } catch {
      if (version === soundVersion.current) setNotice('Audio couldn’t play.')
    }
  }

  useEffect(() => {
    const controller = new AbortController()
    lifetime.current = controller
    return () => {
      controller.abort()
      stopPlayback()
      conversation.current?.abort()
      conversation.current = null
    }
  }, [])

  useEffect(() => {
    if (hosted && autoListen) void startConversation(!welcomePlayed && !turns.length)
    // Opening the panel starts one mic session. Visit updates must not restart it.
  }, [hosted, autoListen])

  async function playGreeting(signal: AbortSignal, onPlaybackStart: () => void) {
    const version = soundVersion.current
    try {
      const reply = await voiceRequest<SpokenReply>('greeting', { catalog: 'izipizi' }, signal)
      if (signal.aborted) return
      onWelcomePlayed()
      if (version !== soundVersion.current) return
      if (reply.audio) await play(reply.audio, () => {
        onPlaybackStart()
        setState('greeting')
      })
    } catch {
      if (!signal.aborted) onWelcomePlayed()
    }
  }

  async function replay() {
    if (busy) return
    if (audioContext?.state === 'suspended') await audioContext.resume().catch(() => undefined)
    if (clip) {
      setNotice('')
      void play(clip)
    }
  }

  function stopConversation() {
    conversation.current?.abort()
    conversation.current = null
    stopPlayback()
    setState('idle')
  }

  async function startConversation(greet = false) {
    if (conversation.current || typedPending) return
    stopPlayback()
    setNotice('')
    const controller = new AbortController()
    conversation.current = controller
    setState('starting')
    const greeting = greet ? (onPlaybackStart: () => void) => playGreeting(controller.signal, onPlaybackStart) : undefined

    try {
      if (!audioContext) throw new Error('Microphone is unavailable')
      await listenForTurns(
        audioContext,
        controller.signal,
        () => setState('listening'),
        (audio, playInterruptibly) => handleUtterance.current(audio, controller.signal, playInterruptibly),
        () => {
          if (controller.signal.aborted) return
          stopConversation()
          setTyping(true)
          setNotice('The microphone disconnected. Start again or type below.')
        },
        greeting,
        undefined,
        stopPlayback,
      )
    } catch {
      if (controller.signal.aborted) return
      stopConversation()
      setTyping(true)
      setNotice('The microphone is unavailable. You can type below.')
    }
  }

  async function receiveUtterance(audio: Blob, signal: AbortSignal, playInterruptibly: PlayInterruptibly) {
    setNotice('')
    setState('transcribing')
    try {
      const requestId = crypto.randomUUID()
      const result = await transcribeRecording(audio, signal, requestId)
      if (signal.aborted) return
      const text = result.text.trim()
      if (!text) {
        setNotice('I didn’t catch that. Try saying it again.')
        return
      }
      setState('replying')
      await requestReply(text, signal, result.language, requestId, playInterruptibly)
    } catch {
      if (!signal.aborted) {
        setNotice('I couldn’t transcribe that. Try again or type below.')
      }
    }
  }

  function toggleVoice() {
    if (hosted) {
      if (conversation.current) stopConversation()
      else void startConversation(!welcomePlayed && !turns.length)
    } else {
      if (demoActive) {
        setIntent(samplePrompt)
        setTyping(true)
      }
      setDemoActive(!demoActive)
    }
  }

  async function send(prompt: string) {
    const value = prompt.trim()
    const signal = lifetime.current?.signal
    if (!value || demoActive || busy || !signal) return
    stopPlayback()
    setNotice('')
    if (!hosted) {
      const previous = [...turns].reverse().find(turn => turn.reply.dishes.length === 1)?.reply.dishes[0]
      onDietaryConcern(value)
      let reply = answerCraving(value, menu, previous)
      if (/\b(?:summari[sz]e|recap|what did we (?:order|choose|discuss))\b/i.test(value)) {
        const discussed = [...new Set(turns.flatMap(turn => turn.reply.dishes.map(dish => dish.name)))].slice(-5)
        const inCart = draft.flatMap(line => menu.filter(dish => dish.id === line.item_id).map(dish => `${line.quantity} ${dish.name}`))
        const submitted = menu.filter(dish => submittedDishIds.includes(dish.id)).map(dish => dish.name)
        const parts = [discussed.length && `We discussed ${discussed.join(', ')}.`, inCart.length && `In your cart: ${inCart.join(', ')}.`,
          submitted.length ? `Sent to staff: ${submitted.join(', ')}.` : 'You haven’t sent an order to staff yet.']
        reply = { text: parts.filter(Boolean).join(' '), dishes: [] }
      } else if (/\b(?:review|reviews|feedback|what (?:do|did) people)\b/i.test(value)) {
        const dish = reply.dishes.find(item => sharedReviews.some(review => review.item_id === item.id))
        const review = dish && sharedReviews.find(item => item.item_id === dish.id)
        if (dish && review) reply = { text: `One diner wrote about ${dish.name}, “${review.text}”`, dishes: [dish] }
      }
      onTurn({ prompt: value, reply })
      setIntent('')
      return
    }
    setTypedPending(true)
    setIntent(value)
    setTyping(true)
    try {
      await requestReply(value, signal)
    } finally {
      if (!signal.aborted) setTypedPending(false)
    }
  }

  async function requestReply(value: string, signal: AbortSignal, language = '', requestId?: string, playInterruptibly?: PlayInterruptibly) {
    const spoken = Boolean(requestId)
    try {
      const result = await voiceRequest<SpokenReply>('turn', {
        text: value,
        history: turns.slice(-80).map(turn => ({ prompt: turn.prompt, text: turn.reply.text, dish_ids: turn.reply.dishes.map(dish => dish.id) })),
        shared_reviews: sharedReviews.slice(-50),
        submitted_dish_ids: submittedDishIds.slice(-50),
        language: lastAnswer?.language ?? '',
        reported_language: language,
        focused_dish: latest?.dishes.length === 1 ? latest.dishes[0].id : '',
        draft,
        ordering_blocked: orderingBlocked,
      }, signal, requestId)
      if (signal.aborted) return
      if (!result.text) {
        if (result.staff_check) onDietaryConcern(value, true)
        if (!spoken) setIntent('')
        return
      }
      onDietaryConcern(value, result.staff_check)
      setClip(null)
      const added = result.edits.length > 0 && !result.staff_check && applyEdits.current(result.edits)
      const reviewCart = !result.staff_check && result.draft?.length === 0
        && (result.edits.length ? added && result.edits.some(edit => edit.quantity > 0) : cartCount > 0)
      const reply = {
        text: result.edits.length && !added ? 'The cart could not be updated. Please review it and try again.' : result.text,
        dishes: result.dish_ids.flatMap(id => menu.find(dish => dish.id === id) ?? []),
      }
      onTurn({ prompt: value, reply, language: result.language })
      setIntent('')
      if (result.audio && (!result.edits.length || added)) {
        setClip(result.audio)
        const audio = result.audio
        if (playInterruptibly) {
          await playInterruptibly(onPlaybackStart => play(audio, () => {
            onPlaybackStart()
            setState('speaking')
          }))
        } else if (!reviewCart) {
          void play(audio)
        }
      } else if (!result.audio) {
        if (spoken && !reviewCart) setNotice('The spoken reply is unavailable.')
      }
      if (reviewCart && !signal.aborted) onReviewCart()
    } catch {
      if (!signal.aborted) {
        if (spoken) setIntent(value)
        setNotice('Chulbuly couldn’t reply. Try again or choose Type instead.')
      }
    }
  }

  const recordingNow = voiceActive || demoActive
  const micLabel = hosted ? voiceActive ? 'Stop voice conversation' : 'Start voice conversation'
    : demoActive ? 'Finish sample voice turn' : 'Start sample voice turn'
  const status = hosted ? {
    idle: typedPending ? 'Replying…' : 'Start voice',
    greeting: 'Saying hello…',
    starting: 'Starting…',
    listening: 'Listening…',
    transcribing: 'Transcribing…',
    replying: 'Replying…',
    speaking: 'Speaking…',
  }[state] : demoActive ? 'Finish sample' : 'Try sample voice'

  return <section className="dining-craving" aria-labelledby="craving-title">
    <div className="craving-voice" data-active={recordingNow}>
      <div className="craving-voice-header">
        <h1 id="craving-title">What are you craving?</h1>
        <div className="craving-voice-controls">
          <Button className="craving-toggle" aria-label={micLabel} aria-pressed={recordingNow} disabled={typedPending} onClick={toggleVoice}>
            {recordingNow ? <Square size={13} fill="currentColor" aria-hidden="true" /> : <VoiceWave />}
            <span aria-hidden="true">{status}</span>
          </Button>
          <span className="fooda-sr" role="status">{status}</span>
          {(!typing || voiceActive) && <Button variant="outline" onClick={() => {
            setDemoActive(false)
            if (voiceActive) stopConversation()
            setTyping(true)
          }}>Type instead</Button>}
        </div>
      </div>
      {typing && !voiceActive && <form className="craving-form" onSubmit={event => { event.preventDefault(); void send(intent) }}>
        <label>Your craving
          <textarea disabled={busy} rows={2} maxLength={600} value={intent}
            placeholder="Ask about a dish or describe a craving…"
            onChange={event => setIntent(event.target.value)} />
        </label>
        <Button type="submit" disabled={busy || demoActive || !intent.trim()}>Ask Chulbuly</Button>
      </form>}
    </div>
    {cartCount > 0 && <Button className="craving-cart" variant="outline" onClick={onReviewCart}>
      <ShoppingBag size={17} aria-hidden="true" /> Review cart · {cartCount} {cartCount === 1 ? 'item' : 'items'}
    </Button>}
    {!latest && !recordingNow && <div className="craving-suggestions" role="group" aria-label="Suggested questions">
      {['Something crispy and vegetarian', 'What’s in the chicken ramen?'].map(suggestion =>
        <Button variant="outline" key={suggestion} disabled={busy || demoActive} onClick={() => void send(suggestion)}>{suggestion}</Button>)}
    </div>}
    {notice && <p className="craving-notice" role="status">{notice}</p>}
    <div className="craving-result">
      <div role="status" className="craving-reply">{latest?.text}</div>
      {clip && !busy && <Button variant="ghost" size="icon" aria-label="Play reply" onClick={() => void replay()}>
        <Volume2 size={18} aria-hidden="true" />
      </Button>}
    </div>
    {!!latest?.dishes.length && <div className="fooda-menu">{latest.dishes.map(renderDish)}</div>}
    {turns.length > 0 && <details className="craving-transcript">
      <summary>Conversation history <ChevronDown size={16} aria-hidden="true" /></summary>
      <ol className="craving-exchanges">
        {turns.map((turn, index) => <li key={index}>
          <p><strong>You</strong> {turn.prompt}</p>
          {turn.reply.text && <p><strong>Chulbuly</strong> {turn.reply.text}</p>}
        </li>)}
      </ol>
    </details>}
  </section>
}
