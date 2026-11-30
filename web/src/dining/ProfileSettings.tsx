import { useRef, useState } from 'react'

interface ProfileSettingsProps {
  staff: boolean
  demo: boolean
  signedIn: boolean
  onSignOut: () => void
  unpaid: boolean
  onViewOrders: () => void
  onSwitchView?: () => void
  onCompare?: () => void
  onOpenHistory: () => void
}

export function ProfileSettings({ staff, demo, signedIn, onSignOut, unpaid, onViewOrders, onSwitchView, onCompare, onOpenHistory }: ProfileSettingsProps) {
  const [open, setOpen] = useState(false)
  const avatar = useRef<HTMLButtonElement>(null)

  function closeSettings() {
    setOpen(false)
    avatar.current?.focus()
  }

  return <div className="fooda-profile">
    <button ref={avatar} className="fooda-avatar" aria-label={staff ? 'Staff settings' : signedIn ? (demo ? 'Guest settings' : 'Diner profile settings') : 'Guest profile settings'}
      aria-expanded={open} aria-controls="profile-settings" onClick={() => setOpen(!open)}>
      {staff ? 'AD' : <span className="fooda-avatar-person" aria-hidden="true" />}
    </button>
    {open && <section className="fooda-profile-popover" id="profile-settings" aria-label="Profile settings" onKeyDown={event => {
      if (event.key === 'Escape') closeSettings()
    }}>
      <div className="fooda-profile-heading">
        <strong>{staff ? 'Staff' : signedIn ? (demo ? 'Guest' : 'Diner profile') : 'Guest profile'}</strong>
        <button className="fooda-secondary fooda-profile-close" aria-label="Close profile settings"
          onClick={closeSettings}>×</button>
      </div>
      {demo && onSwitchView && <button className="fooda-secondary" onClick={() => {
        setOpen(false)
        onSwitchView()
      }}>{staff ? 'Switch to diner view' : 'Switch to staff preview'}</button>}
      {demo && onCompare && <button className="fooda-secondary" onClick={() => {
        setOpen(false)
        onCompare()
      }}>Side-by-side demo</button>}
      {!staff && signedIn && <button className="fooda-secondary" aria-haspopup="dialog" onClick={onOpenHistory}>
        Transcript history
      </button>}
      {!staff && signedIn && <div className="fooda-profile-exit">
        {unpaid ? <>
          <p>Settle your bill before leaving the table.</p>
          <button className="fooda-secondary" onClick={() => {
            setOpen(false)
            onViewOrders()
          }}>View orders</button>
        </> : <button className="fooda-secondary" onClick={() => {
          closeSettings()
          onSignOut()
        }}>{demo ? 'Leave table' : 'Log out'}</button>}
      </div>}
    </section>}
  </div>
}
