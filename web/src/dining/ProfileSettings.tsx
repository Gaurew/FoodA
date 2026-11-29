import { useRef, useState } from 'react'

interface ProfileSettingsProps {
  staff: boolean
  demo: boolean
  signedIn: boolean
  onSignOut: () => void
  onSwitchView: () => void
  onOpenHistory: () => void
}

export function ProfileSettings({ staff, demo, signedIn, onSignOut, onSwitchView, onOpenHistory }: ProfileSettingsProps) {
  const [open, setOpen] = useState(false)
  const avatar = useRef<HTMLButtonElement>(null)

  function closeSettings() {
    setOpen(false)
    avatar.current?.focus()
  }

  return <div className="fooda-profile">
    <button ref={avatar} className="fooda-avatar" aria-label={staff ? 'Demo admin settings' : signedIn ? (demo ? 'Simon Tennessee profile settings' : 'Diner profile settings') : 'Guest profile settings'}
      aria-expanded={open} aria-controls="profile-settings" onClick={() => setOpen(!open)}>
      {staff ? 'AD' : signedIn && demo ? 'ST' : <span className="fooda-avatar-person" aria-hidden="true" />}
    </button>
    {open && <section className="fooda-profile-popover" id="profile-settings" aria-label="Profile settings" onKeyDown={event => {
      if (event.key === 'Escape') closeSettings()
    }}>
      <div className="fooda-profile-heading">
        <strong>{staff ? 'Demo admin' : signedIn ? (demo ? 'Simon Tennessee · Diner' : 'Diner profile') : 'Guest profile'}</strong>
        <button className="fooda-secondary fooda-profile-close" aria-label="Close profile settings"
          onClick={closeSettings}>×</button>
      </div>
      {demo && <button className="fooda-secondary" onClick={() => {
        setOpen(false)
        onSwitchView()
      }}>{staff ? 'Switch to diner view' : 'Switch to demo admin'}</button>}
      {!staff && signedIn && <button className="fooda-secondary" aria-haspopup="dialog" onClick={onOpenHistory}>
        Transcript history
      </button>}
      {!staff && signedIn && <button className="fooda-secondary" onClick={() => {
        setOpen(false)
        onSignOut()
      }}>Log out</button>}
    </section>}
  </div>
}
