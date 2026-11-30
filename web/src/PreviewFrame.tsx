import { useRef, useState, type ReactNode } from 'react'
import { Monitor, PanelLeftClose, PanelLeftOpen, Smartphone, Tablet } from 'lucide-react'
import './preview-frame.css'

const forcePreview = new URLSearchParams(window.location.search).get('preview') === '1'

const devices = [
  { id: 'phone', label: 'Phone', Icon: Smartphone },
  { id: 'tablet', label: 'iPad', Icon: Tablet },
  { id: 'website', label: 'Website', Icon: Monitor },
] as const

type Device = (typeof devices)[number]['id']

export function PreviewFrame({ children }: { children: ReactNode }) {
  const [device, setDevice] = useState<Device>('phone')
  const [expanded, setExpanded] = useState(() => !window.matchMedia('(max-width: 680px)').matches)
  const toggle = useRef<HTMLButtonElement>(null)
  const ToggleIcon = expanded ? PanelLeftClose : PanelLeftOpen

  return <div className="preview-shell" data-device={device} data-force-preview={forcePreview} data-panel-expanded={expanded}>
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
          <button type="button" key={id} aria-pressed={device === id} onClick={() => {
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
    </aside>
    <div className="preview-stage">
      <div className="preview-device">
        <div className="preview-viewport dining-viewport" role="region" aria-label="Dining site preview" tabIndex={0}>
          {children}
        </div>
      </div>
    </div>
  </div>
}
