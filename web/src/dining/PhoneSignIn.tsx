import { useState, type FormEvent } from 'react'

export const usePhoneSignIn = import.meta.env.VITE_DINER_SIGN_IN === 'sms'

export async function requestDinerAuth(action: 'request-code' | 'verify-code' | 'sign-out', body: object) {
  const response = await fetch('/api/diner/auth/' + action, {
    method: 'POST',
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(15_000),
  })
  return response
}

export function PhoneSignIn({ tableId, onSignIn }: { tableId: string; onSignIn: () => void }) {
  const [phone, setPhone] = useState('')
  const [code, setCode] = useState('')
  const [codeSent, setCodeSent] = useState(false)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const number = phone.trim().replace(/[\s()-]/g, '')
  const validPhone = /^\+[1-9]\d{7,14}$/.test(number)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy || !validPhone || (codeSent && !/^\d{6}$/.test(code))) return
    setBusy(true)
    setMessage('')
    try {
      const response = await requestDinerAuth(
        codeSent ? 'verify-code' : 'request-code',
        codeSent ? { phone: number, code, table_id: tableId } : { phone: number, table_id: tableId },
      )
      if (response.status === 204) {
        if (codeSent) onSignIn()
        else setCodeSent(true)
      } else if (response.status === 429) {
        setMessage('Too many attempts. Wait a moment and try again.')
      } else if (codeSent && [400, 401, 410].includes(response.status)) {
        setMessage('That code is incorrect or has expired. Check it or request a new one.')
      } else {
        setMessage('SMS sign-in is unavailable right now. Please try again.')
      }
    } catch {
      setMessage('Couldn’t reach sign-in. Check your connection and try again.')
    } finally {
      setBusy(false)
    }
  }

  return <form className="fooda-sign-in" onSubmit={submit} aria-busy={busy}>
    {codeSent ? <>
      <p>Enter the six-digit code sent to your number ending in {number.slice(-4)}.</p>
      <label>Verification code
        <input autoComplete="one-time-code" inputMode="numeric" maxLength={6} value={code}
          onChange={event => setCode(event.target.value.replace(/\D/g, ''))} autoFocus />
      </label>
    </> : <label>Mobile number
      <input type="tel" autoComplete="tel" placeholder="+91 98765 43210" value={phone}
        aria-describedby="phone-help" onChange={event => setPhone(event.target.value)} />
      <small id="phone-help">Include the country code, such as +91.</small>
    </label>}
    {message && <p role="alert">{message}</p>}
    <button disabled={busy || !validPhone || (codeSent && code.length !== 6)} type="submit">
      {busy ? 'Please wait…' : codeSent ? 'Verify code' : 'Send SMS code'}
    </button>
    {codeSent && <button disabled={busy} className="fooda-secondary" type="button" onClick={() => {
      setCodeSent(false)
      setCode('')
      setMessage('')
    }}>Change number or request a new code</button>}
  </form>
}
