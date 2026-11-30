const DECLINED = /^(?:no(?: thank you| thanks|pe)?|nothing(?: else)?|none|nah[ií]n?(?: thanks)?|kuch nahi|नहीं(?: धन्यवाद)?|कुछ नहीं|बस)$/iu
const AFFIRMED = /^(?:yes|yeah|sure|haan|han|ji haan|हाँ|हां|जी हाँ)(?:[\s,।]+(?:please|जी))?$/iu

export function interpretOrderRequest(text: string) {
  const normalized = text.trim().replace(/[.!?।]+$/, '').replace(/,\s*/g, ' ').trim()
  if (!normalized || AFFIRMED.test(normalized)) return { type: 'ask' } as const
  if (DECLINED.test(normalized)) return { type: 'skip' } as const
  return { type: 'note', text: text.trim().slice(0, 280) } as const
}
