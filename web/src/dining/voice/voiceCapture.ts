import { liveCaptions } from './liveCaptions'
import processorUrl from './conversation-processor.js?url&no-inline'

function pcmRecording(samples: Float32Array, sourceRate: number, wav = false) {
  const rate = 16_000
  const ratio = sourceRate / rate
  const length = Math.floor(samples.length / ratio)
  const header = wav ? 44 : 0
  const buffer = new ArrayBuffer(header + length * 2)
  const view = new DataView(buffer)
  if (wav) {
    for (const [position, label] of [[0, 'RIFF'], [8, 'WAVE'], [12, 'fmt '], [36, 'data']] as const) {
      for (let offset = 0; offset < label.length; offset++) view.setUint8(position + offset, label.charCodeAt(offset))
    }
    view.setUint32(4, buffer.byteLength - 8, true)
    view.setUint32(16, 16, true)
    view.setUint16(20, 1, true)
    view.setUint16(22, 1, true)
    view.setUint32(24, rate, true)
    view.setUint32(28, rate * 2, true)
    view.setUint16(32, 2, true)
    view.setUint16(34, 16, true)
    view.setUint32(40, length * 2, true)
  }
  for (let i = 0; i < length; i++) {
    const start = Math.floor(i * ratio)
    const end = Math.max(start + 1, Math.floor((i + 1) * ratio))
    let sum = 0
    for (let index = start; index < end; index++) sum += samples[index]
    const sample = Math.max(-1, Math.min(1, sum / (end - start)))
    view.setInt16(header + i * 2, Math.round(sample * (sample < 0 ? 32768 : 32767)), true)
  }
  return buffer
}

const loadedProcessors = new WeakMap<AudioContext, Promise<void>>()

type PlayAudio = (onPlaybackStart: () => void) => Promise<void>
export type PlayInterruptibly = (play: PlayAudio) => Promise<void>

export async function listenForTurns(
  context: AudioContext,
  signal: AbortSignal,
  onListening: () => void,
  onAudio: (audio: Blob, playInterruptibly: PlayInterruptibly) => Promise<void>,
  onInputLost: () => void,
  greeting?: PlayAudio,
  onCaption?: (text: string) => void,
  onInterrupt?: () => void,
) {
  if (!context.audioWorklet || !navigator.mediaDevices?.getUserMedia) throw new Error('Microphone unavailable')

  if (!loadedProcessors.has(context)) {
    loadedProcessors.set(context, context.audioWorklet.addModule(processorUrl).catch(error => {
      loadedProcessors.delete(context)
      throw error
    }))
  }
  await Promise.all([context.resume(), loadedProcessors.get(context)])
  if (signal.aborted) return
  const stream = await navigator.mediaDevices.getUserMedia({
    audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
  })
  const tracks = stream.getAudioTracks()
  if (signal.aborted) {
    tracks.forEach(track => track.stop())
    return
  }

  let input: MediaStreamAudioSourceNode | undefined
  let processor: AudioWorkletNode | undefined
  let captions: ReturnType<typeof liveCaptions> | undefined
  function dispose() {
    captions?.close()
    if (processor) {
      processor.onprocessorerror = null
      processor.port.onmessage = null
      processor.port.close()
      processor.disconnect()
    }
    input?.disconnect()
    for (const track of tracks) {
      track.removeEventListener('ended', onInputLost)
      track.stop()
    }
  }

  let captureVersion = 0

  function listen() {
    if (signal.aborted) return
    captions = onCaption ? liveCaptions(onCaption) : undefined
    captureVersion++
    processor?.port.postMessage(captions ? 'listen-live' : 'listen')
    onListening()
  }

  const monitorPlayback: PlayInterruptibly = async play => {
    if (signal.aborted) return
    listen()
    const version = captureVersion
    let started = false
    try {
      await play(() => {
        if (signal.aborted || captureVersion !== version) return
        started = true
        processor?.port.postMessage('playback-started')
      })
    } finally {
      if (started && !signal.aborted && captureVersion === version) {
        processor?.port.postMessage('playback-ended')
        onListening()
      }
    }
  }

  try {
    input = context.createMediaStreamSource(stream)
    processor = new AudioWorkletNode(context, 'fooda-conversation', { channelCount: 1 })
    processor.onprocessorerror = onInputLost
    for (const track of tracks) track.addEventListener('ended', onInputLost, { once: true })
    processor.port.onmessage = async event => {
      if (signal.aborted) return
      if (event.data.interrupt) {
        onInterrupt?.()
        onListening()
        return
      }
      if (event.data.preview) {
        captions?.send(pcmRecording(event.data.preview, context.sampleRate))
        return
      }
      const version = ++captureVersion
      onInterrupt?.()
      captions?.close()
      try {
        const audio = new Blob([pcmRecording(event.data, context.sampleRate, true)], { type: 'audio/wav' })
        await onAudio(audio, monitorPlayback)
      } catch {
        onInputLost()
      } finally {
        if (captureVersion === version) listen()
      }
    }
    input.connect(processor).connect(context.destination)
    signal.addEventListener('abort', dispose, { once: true })
    if (greeting) await monitorPlayback(greeting)
    else listen()
  } catch (error) {
    dispose()
    throw error
  }
}
