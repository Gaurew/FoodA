import fixture from '../../contracts/demo-catalog.json'
import izipizi from '../../contracts/izipizi-catalog.json'

type MenuItem = (typeof fixture.items)[number]
export type Catalog = Omit<typeof fixture, 'restaurant' | 'items'> & {
  restaurant: typeof fixture.restaurant & { location?: string | null }
  items: (Omit<MenuItem, 'price_rupees' | 'available'> & {
    price_rupees: string | null
    available: boolean | null
    category?: string | null
  })[]
}

export const useMockCatalog = import.meta.env.MODE === 'mock'

export async function loadCatalog(signal: AbortSignal): Promise<Catalog> {
  if (useMockCatalog) {
    return selectedCatalog === 'izipizi' ? izipizi : fixture
  }

  const response = await fetch('/api/demo/catalog?catalog=' + selectedCatalog, { signal })
  if (!response.ok) {
    throw new Error('The menu is unavailable.')
  }

  return response.json()
}

export const demoTables = fixture.tables
export const selectedCatalog = new URLSearchParams(window.location.search).get('catalog') === 'demo' ? 'demo' : 'izipizi'
