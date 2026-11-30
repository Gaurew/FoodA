/* AudioWorklet scope. The microphone stays open while each utterance is collected separately. */
class ConversationProcessor extends AudioWorkletProcessor {
  constructor() {
    super()
    this.listening = false
    this.port.onmessage = event => {
      if (event.data === 'playback-ended') {
        this.interruptible = false
        return
      }
      if (!['listen', 'listen-live', 'listen-interrupt', 'listen-interrupt-live'].includes(event.data)) return
      this.interruptible = event.data.startsWith('listen-interrupt')
      this.preview = event.data.endsWith('-live')
      this.previewIndex = 0
      this.frames = []
      this.length = 0
      this.voiced = 0
      this.quiet = 0
      this.listening = true
    }
  }

  process(inputs) {
    const samples = inputs[0]?.[0]
    if (!this.listening || !samples?.length) return true

    let power = 0
    for (const sample of samples) power += sample * sample
    const audible = Math.sqrt(power / samples.length) >= (this.interruptible ? 0.025 : 0.012)

    this.frames.push(samples.slice())
    this.length += samples.length
    if (audible) {
      this.voiced += samples.length
      this.quiet = 0
    } else if (this.voiced) {
      this.quiet += samples.length
    } else if (this.length > sampleRate * 0.25) {
      this.length -= this.frames.shift().length
    }

    if (this.interruptible) {
      if (this.quiet >= sampleRate * 0.08) {
        this.voiced = 0
        this.quiet = 0
        while (this.length > sampleRate * 0.25) this.length -= this.frames.shift().length
      }
      if (this.voiced < sampleRate * 0.24) return true
      this.interruptible = false
      this.port.postMessage({ interrupt: true })
    }

    const pause = this.quiet >= sampleRate * 1.3
    const limit = this.length >= sampleRate * 18
    if (!pause && !limit) {
      if (this.preview && this.voiced >= sampleRate * 0.18) {
        const frameCount = this.frames.length - this.previewIndex
        if (frameCount * samples.length >= sampleRate * 0.2) {
          const audio = new Float32Array(frameCount * samples.length)
          this.frames.slice(this.previewIndex).forEach((frame, index) => audio.set(frame, index * samples.length))
          this.previewIndex = this.frames.length
          this.port.postMessage({ preview: audio }, [audio.buffer])
        }
      }
      return true
    }

    if (this.voiced >= sampleRate * 0.18) {
      const length = this.length - Math.max(0, this.quiet - Math.round(sampleRate * 0.2))
      const utterance = new Float32Array(length)
      let position = 0
      for (const frame of this.frames) {
        const count = Math.min(frame.length, length - position)
        utterance.set(frame.subarray(0, count), position)
        position += count
        if (position === length) break
      }
      this.listening = false
      this.port.postMessage(utterance, [utterance.buffer])
    }
    this.frames = []
    this.previewIndex = 0
    this.length = 0
    this.voiced = 0
    this.quiet = 0
    return true
  }
}

registerProcessor('fooda-conversation', ConversationProcessor)
