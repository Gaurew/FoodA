import { useState } from 'react'

export function DinerSignIn({ onSignIn }: { onSignIn: () => void }) {
  const [code, setCode] = useState('')
  const [invalid, setInvalid] = useState(false)

  return <form className="fooda-sign-in" onSubmit={event => {
    event.preventDefault()
    if (code === '123456') onSignIn()
    else setInvalid(true)
  }}>
    <p>Sign in as Simon Tennessee with demo code <strong>123456</strong>.</p>
    <label>Verification code
      <input inputMode="numeric" maxLength={6} value={code} onChange={event => {
        setCode(event.target.value)
        setInvalid(false)
      }} />
    </label>
    {invalid && <p role="alert">Use the six-digit demo code above.</p>}
    <button type="submit">Sign in to dine</button>
  </form>
}
