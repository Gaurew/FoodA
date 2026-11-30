import izipizi from '../../contracts/izipizi-catalog.json'
import izipiziFeedback from '../../contracts/izipizi-feedback.json'

type MenuItem = (typeof izipizi.items)[number]
export type Catalog = Omit<typeof izipizi, 'restaurant' | 'items' | 'sample_feedback'> & {
  restaurant: Omit<typeof izipizi.restaurant, 'location'> & { location?: string | null }
  items: (Omit<MenuItem, 'available' | 'category' | 'preparation_notes'> & {
    available: boolean | null
    category?: string | null
    preparation_notes: string | null
  })[]
  sample_feedback: { id: string; item_id: string; kind: string; label: string; text: string }[]
}

export const useMockCatalog = import.meta.env.MODE === 'mock'

export async function loadCatalog(signal: AbortSignal): Promise<Catalog> {
  if (useMockCatalog) {
    return {
      ...izipizi,
      sample_feedback: izipiziFeedback.map(sample => ({
        id: 'sample_' + sample.item_id,
        item_id: sample.item_id,
        kind: 'seeded_feedback',
        label: `Sample feedback · ${sample.would_recommend} of ${sample.responses} would recommend`,
        text: sample.text,
      })),
    }
  }

  const response = await fetch('/api/demo/catalog', { signal })
  if (!response.ok) {
    throw new Error('The menu is unavailable.')
  }

  return response.json()
}
