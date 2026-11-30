import { BookOpen, MapPin, MessageCircle, Utensils } from 'lucide-react'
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
  return <section className="dining-landing">
    <div className="landing-copy">
      <p className="landing-context"><Utensils size={15} aria-hidden="true" /> {restaurant}{table && ' · ' + table}</p>
      <h1>Good food.<br /><em>Better company.</em></h1>
      <p className="landing-description">Settle in. Explore the menu or ask Chulbuly to help you find something you’ll love.</p>
      {table ? <Button size="large" onClick={onStart}>Start dining</Button>
        : <p role="alert">This table link is unavailable. Ask staff for the table QR.</p>}
      {location && <p className="landing-location"><MapPin size={15} aria-hidden="true" /> {location}</p>}
    </div>
    {hero && <figure className="landing-image">
      <img src={dishPhoto(hero)} alt={'Illustration of ' + hero.name} fetchPriority="high" />
      <figcaption>{hero.name} <span>Illustrative photo</span></figcaption>
    </figure>}
    <footer className="landing-footer">
      <span>{izipizi ? 'Published menu snapshot' : 'Fictional café'}</span>
      <a href={izipizi ? '/?catalog=demo' : '/?catalog=izipizi'}>{izipizi ? 'Juniper Café' : 'Izipizi Street'}</a>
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
      <div className="assistant-mark"><MessageCircle size={21} aria-hidden="true" /></div>
      <h1>Find what hits<br className="desktop-break" /> the spot.</h1>
      <p>Tell Chulbuly what you’re in the mood for, get a recommendation, or go straight to the menu.</p>
      <div className="dining-actions">
        <Button size="large" variant="accent" onClick={onCraving}><MessageCircle size={17} aria-hidden="true" /> Tell us what you are craving</Button>
        <Button size="large" variant="outline" onClick={onMenu}><BookOpen size={17} aria-hidden="true" /> Browse menu</Button>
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
