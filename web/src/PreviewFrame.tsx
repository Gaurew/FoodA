import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Monitor, PanelLeftClose, PanelLeftOpen, Smartphone, Tablet } from 'lucide-react'
import { PreviewVoiceKey } from './PreviewVoiceKey'
import { useMockCatalog } from './catalog'
import './preview-frame.css'

const forcePreview = new URLSearchParams(window.location.search).get('preview') === '1'

const devices = [
  { id: 'phone', label: 'Phone', Icon: Smartphone },
  { id: 'tablet', label: 'iPad', Icon: Tablet },
  { id: 'website', label: 'Website', Icon: Monitor },
] as const

type Device = (typeof devices)[number]['id']

export function PreviewFrame({ children, voiceUnconfigured, split, onCloseSplit, staffViewportRef }: {
  children: ReactNode
  voiceUnconfigured: boolean
  split: boolean
  onCloseSplit: () => void
  staffViewportRef: (node: HTMLDivElement | null) => void
}) {
  const [device, setDevice] = useState<Device>('phone')
  const [expanded, setExpanded] = useState(() => !window.matchMedia('(max-width: 680px)').matches)
  const [keySetup, setKeySetup] = useState(false)
  const [noticeDismissed, setNoticeDismissed] = useState(false)
  const toggle = useRef<HTMLButtonElement>(null)
  const ToggleIcon = expanded ? PanelLeftClose : PanelLeftOpen

  useEffect(() => {
    if (keySetup && expanded) document.getElementById('preview-sarvam-key')?.focus()
  }, [keySetup, expanded])

  return <div className="preview-shell" data-device={split ? 'split' : device} data-force-preview={forcePreview || keySetup || split} data-panel-expanded={expanded}>
    <aside className="preview-sidebar" aria-label="Device preview">
      <div className="preview-sidebar-header">
        {expanded && <span>Preview</span>}
        <button ref={toggle} type="button" className="preview-toggle" aria-label={expanded ? 'Collapse device panel' : 'Expand device panel'}
          aria-controls="preview-devices" aria-expanded={expanded} onClick={() => setExpanded(!expanded)}>
          <ToggleIcon aria-hidden="true" size={20} />
        </button>
      </div>
      <div className="preview-devices" id="preview-devices" role="group" aria-label="Preview device" hidden={!expanded}>
        {devices.map(({ id, label, Icon }) =>
          <button type="button" key={id} aria-pressed={!split && device === id} onClick={() => {
            if (split) onCloseSplit()
            setDevice(id)
            if (window.matchMedia('(max-width: 680px)').matches) {
              setExpanded(false)
              toggle.current?.focus()
            }
          }}>
            <Icon aria-hidden="true" size={18} />
            {label}
          </button>)}
      </div>
      {expanded && !useMockCatalog && <PreviewVoiceKey />}
    </aside>
    <div className="preview-stage">
      {split && <div className="preview-split-toolbar">
        <strong>Guest &amp; Staff</strong>
        <button type="button" onClick={onCloseSplit}>Exit side-by-side</button>
      </div>}
      <div className="preview-device">
        <div className="preview-viewport dining-viewport" role="region" aria-label={split ? 'Guest phone' : 'Dining site preview'} tabIndex={0}>
          {voiceUnconfigured && !noticeDismissed && <div className="preview-voice-notice">
            <p role="status"><strong>Voice needs a Sarvam API key.</strong> Add your key to try voice. You can still use the text demo.</p>
            <div>
              <button type="button" onClick={() => { setKeySetup(true); setExpanded(true) }}>Add API key</button>
              <button type="button" onClick={() => setNoticeDismissed(true)}>Dismiss</button>
            </div>
          </div>}
          {children}
        </div>
      </div>
      {split && <div className="preview-device">
        <div ref={staffViewportRef} className="preview-viewport dining-viewport" role="region" aria-label="Staff phone" tabIndex={0} />
      </div>}
    </div>
  </div>
}
