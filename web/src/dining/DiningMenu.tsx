import { useRef, type ReactNode } from 'react'
import { ChevronDown, Search, X } from 'lucide-react'
import { Button } from '../components/ui/button'
import { Input } from '../components/ui/input'
import { isDrink, matchesSearch, type Dish } from './menuPresentation'

export const emptyMenuFilters = { query: '', group: 'All', category: '' }

export function DiningMenu({ items, filters, onFilters, renderDish, snapshot }: {
  items: Dish[]
  filters: typeof emptyMenuFilters
  onFilters: (filters: typeof emptyMenuFilters) => void
  renderDish: (dish: Dish) => ReactNode
  snapshot: boolean
}) {
  const { group, category, query } = filters
  const searchInput = useRef<HTMLInputElement>(null)

  const grouped = items.filter(item => group === 'All' || isDrink(item) === (group === 'Drinks'))
  const categories = [...new Set(grouped.flatMap(item => item.category ?? []))]
  const filtered = grouped.filter(item => (!category || item.category === category) && matchesSearch(item, query))
  const sections = new Map<string, Dish[]>()
  for (const dish of filtered) {
    const title = dish.category || 'All dishes'
    if (!sections.has(title)) sections.set(title, [])
    sections.get(title)?.push(dish)
  }

  return <section className="dining-menu" aria-labelledby="menu-title">
    <h1 id="menu-title">The menu</h1>
    <div className="menu-filters">
      <div className="menu-search">
        <Search size={19} aria-hidden="true" />
        <Input ref={searchInput} type="search" aria-label="Search menu" placeholder="Search dishes, drinks or ingredients"
          value={query} onChange={event => onFilters({ ...filters, query: event.target.value })} />
        {query && <Button variant="ghost" size="icon" aria-label="Clear search" onClick={() => {
          searchInput.current?.focus()
          onFilters({ ...filters, query: '' })
        }}><X size={16} aria-hidden="true" /></Button>}
      </div>
      {snapshot && <div className="menu-filter-row">
        <div className="menu-groups" role="group" aria-label="Menu type">{['All', 'Food', 'Drinks'].map(type =>
          <Button key={type} variant="outline" aria-pressed={group === type} onClick={() => { if (group !== type) onFilters({ ...filters, group: type, category: '' }) }}>{type}</Button>)}</div>
        <div className="menu-category">
          <select aria-label="Menu category" value={category} onChange={event => onFilters({ ...filters, category: event.target.value })}>
            <option value="">All categories</option>
            {categories.map(name => <option key={name}>{name}</option>)}
          </select>
          <ChevronDown size={16} aria-hidden="true" />
        </div>
      </div>}
    </div>
    {snapshot && <p className="menu-source">Published menu snapshot. Ask staff about current prices, availability and allergies.</p>}
    {!filtered.length && <p role="status">No menu items found. Try a different search.</p>}
    {[...sections].map(([name, dishes]) => <section className="menu-section" key={name}>
      <h2>{name}</h2><div className="fooda-menu">{dishes.map(renderDish)}</div>
    </section>)}
  </section>
}
