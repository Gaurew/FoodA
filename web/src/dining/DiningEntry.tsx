import { ArrowRight, MapPin, Mic } from 'lucide-react'
import { Button } from '../components/ui/button'
import { dishPhoto, type Dish } from './menuPresentation'

export function DiningEntry({ restaurant, table, location, hero, onStart, onStaff, izipizi }: {
  restaurant: string
  table?: string
  location?: string | null
  hero?: Dish
  onStart: () => void
  onStaff: () => void
  izipizi: boolean
}) {
  const catalogQuery = new URLSearchParams({ catalog: izipizi ? 'demo' : 'izipizi' })
  if (new URLSearchParams(window.location.search).get('preview') === '1') catalogQuery.set('preview', '1')

  return <section className="dining-landing">
    <div className="landing-feature">
      <div className="landing-copy">
        {table && <p className="landing-context">{table}</p>}
        <h1>{restaurant}</h1>
        <p className="landing-description">Tell us what you’re craving, or browse the menu and order at your table.</p>
        {table ? <Button size="large" onClick={onStart}>Start dining <ArrowRight size={18} aria-hidden="true" /></Button>
          : <p role="alert">This table link is unavailable. Ask staff for the table QR.</p>}
        {location && <p className="landing-location"><MapPin size={15} aria-hidden="true" /> {location}</p>}
      </div>
      {hero && <figure className="landing-image">
        <img src={dishPhoto(hero)} alt="" fetchPriority="high" />
        <figcaption>{hero.name} <span>Illustrative photo</span></figcaption>
      </figure>}
    </div>
    <footer className="landing-footer">
      <span>{izipizi ? 'Published menu snapshot' : 'Fictional café'}</span>
      <a href={'/?' + catalogQuery.toString()}>{izipizi ? 'Juniper Café' : 'Izipizi Street'}</a>
      <a href={izipizi ? '/staff' : '/staff?catalog=demo'} onClick={event => { event.preventDefault(); onStaff() }}>Staff preview</a>
    </footer>
  </section>
}

export function DiningHome({ onCraving, onMenu, features, onFeature }: {
  onCraving: () => void
  onMenu: () => void
  features: Dish[]
  onFeature: (dish: Dish) => void
}) {
  return <section className="dining-home">
    <div className="dining-intro">
      <h1>What sounds good?</h1>
      <p>Tell Chulbuly what you’re craving, or ask about a dish on the menu.</p>
      <div className="dining-actions">
        <Button size="large" onClick={onCraving}><Mic size={18} aria-hidden="true" /> Ask Chulbuly</Button>
        <Button size="large" variant="outline" onClick={onMenu}>Browse menu <ArrowRight size={17} aria-hidden="true" /></Button>
      </div>
    </div>
    {features.length > 0 && <section className="dining-features" aria-labelledby="on-the-menu">
      <h2 id="on-the-menu">On the menu</h2>
      <div className="feature-grid">{features.map(dish => <button type="button" className="feature-card" key={dish.id} onClick={() => onFeature(dish)}>
        <img src={dishPhoto(dish)} alt="" />
        <span>{dish.name}<small>Illustrative photo</small></span>
      </button>)}</div>
    </section>}
  </section>
}
