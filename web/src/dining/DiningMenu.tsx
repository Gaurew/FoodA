import { useState, type ReactNode } from 'react'
import { Search } from 'lucide-react'
import { Button } from '../components/ui/button'
import { Input } from '../components/ui/input'
import { featuredDrinks, featuredFood, isDrink, matchesSearch, type Dish } from './menuPresentation'

export function DiningMenu({ items, initialQuery, renderDish, snapshot }: {
  items: Dish[]
  initialQuery: string
  renderDish: (dish: Dish) => ReactNode
  snapshot: boolean
}) {
  const [group, setGroup] = useState('All')
  const [category, setCategory] = useState('')
  const [query, setQuery] = useState(initialQuery)

  const grouped = items.filter(item => group === 'All' || isDrink(item) === (group === 'Drinks'))
  const categories = [...new Set(grouped.flatMap(item => item.category ?? []))]
  const filtered = grouped.filter(item => (!category || item.category === category) && matchesSearch(item, query))
  const featured = [...featuredFood, ...featuredDrinks]
  const highlights = !query.trim() && !category ? featured.flatMap(id => filtered.find(item => item.id === id) ?? []) : []
  const sections = new Map<string, Dish[]>()
  for (const dish of filtered) {
    const title = dish.category || 'All dishes'
    if (!sections.has(title)) sections.set(title, [])
    sections.get(title)?.push(dish)
  }

  return <section className="dining-menu" aria-labelledby="menu-title">
    <h1 id="menu-title">The menu</h1>
    {snapshot && <p className="dining-muted">Prices from the published menu. Ask staff about current availability, prices and allergies.</p>}
    <div className="menu-filters">
      <label className="menu-search"><Search size={19} aria-hidden="true" /><Input type="search" aria-label="Search menu" placeholder="Search dishes, drinks or ingredients"
        value={query} onChange={event => setQuery(event.target.value)} /></label>
      {snapshot && <div className="menu-filter-row">
        <div className="menu-groups" role="group" aria-label="Menu type">{['All', 'Food', 'Drinks'].map(type =>
          <Button key={type} variant="outline" aria-pressed={group === type} onClick={() => { setGroup(type); setCategory('') }}>{type}</Button>)}</div>
        <select aria-label="Menu category" value={category} onChange={event => setCategory(event.target.value)}>
          <option value="">All categories</option>
          {categories.map(name => <option key={name}>{name}</option>)}
        </select>
      </div>}
    </div>
    {!filtered.length && <p role="status">No menu items found. Try a different search.</p>}
    {highlights.length > 0 && <section className="menu-section"><h2>Featured</h2><div className="fooda-menu">{highlights.map(renderDish)}</div></section>}
    {[...sections].map(([name, dishes]) => <section className="menu-section" key={name}>
      <h2>{name}</h2><div className="fooda-menu">{dishes.map(renderDish)}</div>
    </section>)}
  </section>
}
