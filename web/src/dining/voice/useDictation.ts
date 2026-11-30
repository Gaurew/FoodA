import { useEffect, useRef, useState } from 'react'
import { listenForTurns } from './voiceCapture'
import { transcribeRecording } from './voiceApi'

export function useDictation(onText: (text: string, language: string) => void) {
  const [status, setStatus] = useState('')
  const [recording, setRecording] = useState(false)
  const active = useRef<AbortController | null>(null)

  useEffect(() => () => active.current?.abort(), [])

  async function dictate(beforeCapture?: (signal: AbortSignal) => Promise<void>) {
    if (active.current) {
      active.current.abort()
      active.current = null
      setRecording(false)
      setStatus('')
      return
    }
    const controller = new AbortController()
    active.current = controller
    setRecording(true)
    setStatus('Opening microphone…')
    const stop = () => {
      controller.abort()
      if (active.current !== controller) return
      active.current = null
      setRecording(false)
    }

    try {
      const context = new AudioContext()
      controller.signal.addEventListener('abort', () => { void context.close().catch(() => undefined) }, { once: true })
      await beforeCapture?.(controller.signal)
      if (controller.signal.aborted) return
      await listenForTurns(context, controller.signal, () => setStatus('Listening…'), async audio => {
        setStatus('Transcribing…')
        try {
          const result = await transcribeRecording(audio, controller.signal)
          if (controller.signal.aborted) return
          const text = result.text.trim()
          if (text) onText(text, result.language)
          setStatus(text ? '' : 'No words were recognized.')
        } catch {
          if (!controller.signal.aborted) setStatus('Couldn’t transcribe the recording.')
        } finally {
          stop()
        }
      }, () => {
        if (!controller.signal.aborted) setStatus('The microphone disconnected.')
        stop()
      })
    } catch {
      if (!controller.signal.aborted) setStatus('Microphone unavailable. You can type instead.')
      stop()
    }
  }

  return { status, recording, dictate }
}
