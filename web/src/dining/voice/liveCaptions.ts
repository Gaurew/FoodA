export function liveCaptions(onCaption: (text: string) => void) {
  let socket: WebSocket | undefined
  let queued: ArrayBuffer[] = []
  let ended = false

  return {
    send(audio: ArrayBuffer) {
      if (ended) return
      if (!socket) {
        const url = new URL('/api/demo/voice/captions', window.location.href)
        url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:'
        socket = new WebSocket(url)
        socket.onopen = () => {
          for (const chunk of queued) socket?.send(chunk)
          queued = []
        }
        socket.onmessage = event => {
          const { text } = JSON.parse(event.data)
          if (!ended && typeof text === 'string') onCaption(text)
        }
      }
      if (socket.readyState === WebSocket.OPEN && socket.bufferedAmount < 32_000) socket.send(audio)
      else if (socket.readyState === WebSocket.CONNECTING && queued.length < 24) queued.push(audio)
    },
    close() {
      ended = true
      queued = []
      socket?.close()
    },
  }
}
