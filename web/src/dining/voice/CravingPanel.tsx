import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Volume2 } from 'lucide-react'
import { Button } from '../../components/ui/button'
import { selectedCatalog } from '../../catalog'
import { answerCraving } from '../craving'
import { dinerGreeting, transcribeRecording, voiceRequest, type CartEdit, type DraftLine, type SpokenReply } from './voiceApi'
import type { Dish } from '../menuPresentation'
import { VoiceWave } from '../VoiceWave'
import { interpretOrderRequest } from '../cart/orderRequest'
import { listenForTurns, type PlayInterruptibly } from './voiceCapture'

export type CravingTurn = {
  prompt: string
  reply: ReturnType<typeof answerCraving>
  language?: string
}

type VoiceState = 'idle' | 'greeting' | 'starting' | 'listening' | 'transcribing' | 'replying' | 'speaking'

export function CravingPanel({ menu, restaurant, hosted, audioContext, turns, onTurn, renderDish, samplePrompt,
  onDietaryConcern, onCartEdits, orderingBlocked, draft, onDraft, welcomePlayed, onWelcomePlayed, onReviewCart, onAdditionalRequest }: {
  menu: Dish[]
  restaurant: string
  hosted: boolean
  audioContext: AudioContext | null
  turns: CravingTurn[]
  onTurn: (turn: CravingTurn) => void
  renderDish: (dish: Dish) => ReactNode
  samplePrompt: string
  onDietaryConcern: (prompt: string, staffCheck?: boolean) => void
  onCartEdits: (edits: CartEdit[]) => boolean
  orderingBlocked: boolean
  draft: DraftLine[]
  onDraft: (draft: DraftLine[]) => void
  welcomePlayed: boolean
  onWelcomePlayed: () => void
  onReviewCart: () => void
  onAdditionalRequest: (note?: string) => void
}) {
  const [intent, setIntent] = useState('')
  const [demoActive, setDemoActive] = useState(false)
  const [typing, setTyping] = useState(false)
  const [state, setState] = useState<VoiceState>('idle')
  const [notice, setNotice] = useState('')
  const [cartUpdated, setCartUpdated] = useState(false)
  const [clip, setClip] = useState<string | null>(null)
  const [typedPending, setTypedPending] = useState(false)
  const [heard, setHeard] = useState('')
  const [caption, setCaption] = useState('')
  const awaitingRequest = useRef(false)
  const conversation = useRef<AbortController | null>(null)
  const handleUtterance = useRef(receiveUtterance)
  useEffect(() => { handleUtterance.current = receiveUtterance })

  const playback = useRef<AudioBufferSourceNode | null>(null)
  const soundVersion = useRef(0)
  const lifetime = useRef<AbortController>(null)
  const applyEdits = useRef(onCartEdits)
  useEffect(() => { applyEdits.current = onCartEdits }, [onCartEdits])
  const intro = dinerGreeting(restaurant)
  const latest = turns.at(-1)?.reply
  const voiceActive = state !== 'idle'
  const busy = voiceActive || typedPending

  function stopPlayback() {
    soundVersion.current++
    playback.current?.stop()
    playback.current = null
  }

  async function play(audio: string) {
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
        } catch (error) {
          source.disconnect()
          reject(error)
        }
      })
    } catch {
      if (version === soundVersion.current) setNotice('Tap the speaker button to play the reply, or read it below.')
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
    if (hosted) void startConversation(!welcomePlayed && !turns.length)
    // Opening the panel starts one mic session. Visit updates must not restart it.
  }, [hosted])

  async function playGreeting(signal: AbortSignal) {
    const version = soundVersion.current
    try {
      const reply = await voiceRequest<SpokenReply>('greeting', { catalog: selectedCatalog }, signal)
      if (signal.aborted) return
      onWelcomePlayed()
      setClip(reply.audio)
      if (reply.audio && version === soundVersion.current) await play(reply.audio)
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
    setCaption('')
    setState('idle')
  }

  async function startConversation(greet = false) {
    if (conversation.current || typedPending) return
    stopPlayback()
    setNotice('')
    const controller = new AbortController()
    conversation.current = controller
    setState(greet ? 'greeting' : 'starting')
    const greeting = greet ? playGreeting(controller.signal) : undefined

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
        setCaption,
        stopPlayback,
      )
    } catch {
      await greeting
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
      setCaption('')
      const text = result.text.trim()
      if (!text) {
        setNotice('I didn’t catch that. Try saying it again.')
        return
      }
      setHeard(text)
      setState('replying')
      await requestReply(text, signal, result.language, requestId, playInterruptibly)
    } catch {
      if (!signal.aborted) {
        setCaption('')
        setNotice('I couldn’t transcribe that. Try again or type below.')
      }
    }
  }

  function toggleVoice() {
    if (hosted) {
      if (conversation.current) stopConversation()
      else void startConversation()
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
    setHeard('')
    if (!hosted) {
      const previous = [...turns].reverse().find(turn => turn.reply.dishes.length === 1)?.reply.dishes[0]
      onDietaryConcern(value)
      onTurn({ prompt: value, reply: answerCraving(value, menu, previous) })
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
    if (awaitingRequest.current) {
      const request = interpretOrderRequest(value)
      if (request.type === 'ask') {
        setNotice('Please tell me what you’d like the staff to know.')
        setIntent('')
        return
      }
      awaitingRequest.current = false
      onAdditionalRequest(request.type === 'note' ? request.text : undefined)
      return
    }
    try {
      const result = await voiceRequest<SpokenReply>('turn', {
        text: value,
        history: turns.slice(-6).map(turn => ({ prompt: turn.prompt, text: turn.reply.text })),
        language: turns.at(-1)?.language ?? '',
        reported_language: language,
        focused_dish: latest?.dishes.length === 1 ? latest.dishes[0].id : '',
        draft,
        ordering_blocked: orderingBlocked,
      }, signal, requestId)
      if (signal.aborted) return
      if (!result.text) {
        if (result.staff_check) onDietaryConcern(value, true)
        return
      }
      onDietaryConcern(value, result.staff_check)
      setClip(null)
      const added = result.edits.length > 0 && !result.staff_check && applyEdits.current(result.edits)
      if (result.draft && (!result.edits.length || added)) onDraft(result.draft)
      if (result.edits.length) {
        awaitingRequest.current = added
        setCartUpdated(added)
      }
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
          setState('speaking')
          await playInterruptibly(() => play(audio))
        } else {
          await play(audio)
        }
      } else if (!result.audio) {
        setNotice('The spoken reply is unavailable. You can read it below.')
      }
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
    idle: typedPending ? 'Chulbuly is replying…' : 'Tap to start a conversation',
    greeting: 'Chulbuly is saying hello… Speak to interrupt.',
    starting: 'Opening the microphone…',
    listening: 'Listening… Tap the mic to stop.',
    transcribing: 'Transcribing…',
    replying: 'Chulbuly is replying…',
    speaking: 'Chulbuly is speaking… Speak to interrupt.',
  }[state] : demoActive ? 'Tap again to load an editable example' : 'Tap to try a sample voice turn'

  return <section className="dining-craving" aria-labelledby="craving-title">
    <div className="fooda-voice craving-voice" data-demo-active={recordingNow}>
      <div className="fooda-voice-prompt">
        <h1 id="craving-title">What are you craving?</h1>
        <button type="button" className="fooda-mic" aria-label={micLabel} disabled={typedPending}
          aria-pressed={recordingNow} aria-describedby="craving-voice-status" onClick={toggleVoice}><VoiceWave /></button>
        <p id="craving-voice-status" role="status">{status}</p>
      </div>
      <div className="fooda-voice-input craving-input">
        <div className="craving-intro">
          <p>{intro}</p>
          {clip && !busy && <Button variant="ghost" size="icon" aria-label={latest ? 'Play reply' : 'Play introduction'} onClick={() => void replay()}>
            <Volume2 size={18} aria-hidden="true" />
          </Button>}
        </div>
        {typing && !voiceActive ? <form className="craving-form" onSubmit={event => { event.preventDefault(); void send(intent) }}>
          <label>{cartUpdated ? 'Additional request' : 'Your craving'}
            <textarea disabled={busy} rows={2} maxLength={600} value={intent} placeholder="Ask about a dish or describe a craving…"
              onChange={event => setIntent(event.target.value)} />
          </label>
          <Button type="submit" disabled={busy || demoActive || !intent.trim()}>{cartUpdated ? 'Continue to review' : 'Ask Chulbuly'}</Button>
        </form> : <Button variant="outline" onClick={() => {
          setDemoActive(false)
          if (voiceActive) stopConversation()
          setTyping(true)
        }}>Type instead</Button>}
      </div>
    </div>
    {!latest && <div className="craving-suggestions" role="group" aria-label="Suggested questions">
      {['Something crispy and vegetarian', 'What’s in the chicken ramen?'].map(suggestion =>
        <Button variant="outline" key={suggestion} disabled={busy || demoActive} onClick={() => void send(suggestion)}>{suggestion}</Button>)}
    </div>}
    {notice && <p role="status">{notice}</p>}
    {(caption || heard) && <p className="craving-transcript" aria-live={caption ? 'off' : 'polite'}>
      <strong>{caption ? 'Live transcript' : 'You said'}</strong> {caption || heard}
    </p>}
    <div role="status" className="craving-reply">{latest?.text}</div>
    {draft.length > 0 && <section aria-label="Discussed choices" className="fooda-panel craving-draft">
      <strong>Discussed choices</strong>
      <ul>{draft.map(line => {
        const dish = menu.find(item => item.id === line.item_id)
        return dish && <li key={line.item_id}>{line.quantity} × {dish.name}{line.mild > 0 ? ` · ${line.mild} mild` : ''}</li>
      })}</ul>
      <p>When you’re ready, say or type “Add these to my cart”.</p>
    </section>}
    {cartUpdated && <Button variant="outline" onClick={onReviewCart}>Review cart</Button>}
    {!!latest?.dishes.length && <div className="fooda-menu">{latest.dishes.map(renderDish)}</div>}
  </section>
}
