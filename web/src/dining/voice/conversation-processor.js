/* AudioWorklet scope. The microphone stays open while each utterance is collected separately. */
const listeningThreshold = 0.012
const playbackThreshold = 0.038
const interruptionSeconds = 0.32
const echoTailSeconds = 0.16

class ConversationProcessor extends AudioWorkletProcessor {
  constructor() {
    super()
    this.listening = false
    this.port.onmessage = event => {
      if (event.data === 'playback-started') {
        this.interruptible = true
        this.echoTail = 0
        this.clearUtterance()
        return
      }
      if (event.data === 'playback-ended') {
        // Unconfirmed playback audio must never count toward the next diner turn.
        if (this.interruptible) {
          this.clearUtterance()
          this.echoTail = Math.round(sampleRate * echoTailSeconds)
        }
        this.interruptible = false
        return
      }
      if (event.data !== 'listen' && event.data !== 'listen-live') return
      this.interruptible = false
      this.echoTail = 0
      this.preview = event.data === 'listen-live'
      this.clearUtterance()
      this.listening = true
    }
  }

  clearUtterance() {
    this.frames = []
    this.previewIndex = 0
    this.length = 0
    this.voiced = 0
    this.quiet = 0
  }

  process(inputs) {
    const samples = inputs[0]?.[0]
    if (!this.listening || !samples?.length) return true

    let power = 0
    for (const sample of samples) power += sample * sample
    const settling = this.echoTail > 0
    const threshold = this.interruptible || settling ? playbackThreshold : listeningThreshold
    const audible = Math.sqrt(power / samples.length) >= threshold
    this.echoTail = Math.max(0, this.echoTail - samples.length)

    this.frames.push(settling && !audible ? new Float32Array(samples.length) : samples.slice())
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
      if (this.voiced < sampleRate * interruptionSeconds) return true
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
    this.clearUtterance()
    return true
  }
}

registerProcessor('fooda-conversation', ConversationProcessor)
