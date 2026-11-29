import fixture from '../../contracts/demo-catalog.json'

export type Catalog = typeof fixture

export const useMockCatalog = import.meta.env.MODE === 'mock'

export async function loadCatalog(signal: AbortSignal): Promise<Catalog> {
  if (useMockCatalog) {
    return fixture
  }

  const response = await fetch('/api/demo/catalog', { signal })
  if (!response.ok) {
    throw new Error('The menu is unavailable.')
  }

  return response.json()
}
