import { useState } from 'react'
import { VoiceWave } from './VoiceWave'

const moods = [
  ['🌶️', 'Spicy'], ['🍲', 'Comforting'], ['✨', 'Crispy'], ['🌿', 'Vegetarian'],
]

interface CravingPanelProps {
  intent: string
  choices: string[]
  onIntent: (value: string) => void
  onChoice: (value: string) => void
  onSubmit: () => void
}

export function CravingPanel({ intent, choices, onIntent, onChoice, onSubmit }: CravingPanelProps) {
  const [typing, setTyping] = useState(Boolean(intent))
  const [demoActive, setDemoActive] = useState(false)

  return <section className="fooda-voice" data-demo-active={demoActive}>
    <div className="fooda-voice-prompt">
      <h1>What are you craving?</h1>
      <button className="fooda-mic" aria-label={demoActive ? 'Finish voice demo' : 'Start voice demo'}
        aria-pressed={demoActive} onClick={() => {
          if (demoActive) {
            onIntent('Something spicy and comforting, with tender chicken')
            setTyping(true)
          }
          setDemoActive(!demoActive)
        }}>
        <VoiceWave />
      </button>
      <p role="status">{demoActive ? 'Voice demo in progress' : 'Tap to try the voice demo'}</p>
    </div>
    <div className="fooda-voice-input">
      {typing ? <label>Your craving
        <textarea autoFocus rows={2} value={intent} placeholder="Spicy, comforting, tender chicken…"
          onChange={event => onIntent(event.target.value)} />
      </label> : <button className="fooda-secondary" onClick={() => setTyping(true)}>Type instead</button>}
      <div className="fooda-controls">{moods.map(([icon, mood]) =>
        <button key={mood} aria-pressed={choices.includes(mood)} onClick={() => onChoice(mood)}>
          <span aria-hidden="true">{icon}</span> {mood}
        </button>)}</div>
      <button disabled={demoActive || (!intent.trim() && !choices.length)} onClick={onSubmit}>See suggestions</button>
    </div>
  </section>
}
