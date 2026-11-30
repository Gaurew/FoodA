import { selectedCatalog } from '../../catalog'

export type DraftLine = { item_id: string; quantity: number; mild: number }
export type CartEdit = DraftLine & { operation: 'add' | 'set' }

export type SpokenReply = {
  text: string
  language: string
  audio: string | null
  dish_ids: string[]
  edits: CartEdit[]
  draft: DraftLine[] | null
  staff_check: boolean
}

export function dinerGreeting(restaurant: string) {
  return `Hi! ${restaurant} में आपका welcome है। मैं Chulbuly हूँ। बताइए, आज क्या खाने या पीने का मन है?`
}

export async function voiceRequest<T>(path: string, body: object | Blob, signal: AbortSignal, requestId?: string): Promise<T> {
  const response = await fetch('/api/demo/voice/' + path + '?catalog=' + selectedCatalog, {
    method: 'POST',
    headers: {
      'Content-Type': body instanceof Blob ? body.type : 'application/json',
      ...(requestId && { 'X-FoodA-Voice-ID': requestId }),
    },
    body: body instanceof Blob ? body : JSON.stringify(body),
    signal,
  })
  if (!response.ok) throw new Error('Voice request failed')
  return response.json() as Promise<T>
}

export function transcribeRecording(audio: Blob, signal: AbortSignal, requestId = crypto.randomUUID()) {
  return voiceRequest<{ text: string; language: string }>('transcript', audio, signal, requestId)
}
