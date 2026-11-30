import type { Catalog } from '../catalog'

const demoPhotos = new Set(['ramen_chicken', 'lotus_root', 'sesame_corn'])

export const featuredFood = [
  'soup_noodles_tori_paitan_ramen',
  'soups_spicy_tom_yum_soup_bowl',
  'dim_sum_and_bao_crystal_vegetable_dimsum',
  'veg_sushi_rolls_sukuna',
  'non_veg_sushi_rolls_naruto',
]

export const featuredDrinks = [
  'matcha_tea_house_strawberry_yuzu_matcha',
  'black_bear_boba_thai_milk_tea_chewing_boba',
  'kopi_vietnamese_phin_filter',
  'tonics_restoratives_lychee_rose_tonic',
  'cocktails_thai_picante',
]

const photos = new Set([...featuredFood, ...featuredDrinks])
const drinkCategories = new Set([
  'Black Bear Boba', 'Manual Brews', 'Coffee Cocktails', 'Smoothies', 'Tonics & Restoratives', 'Kopi',
  'Matcha & Tea House', 'Cocktails', 'Beer', 'Gin', 'Whiskey', 'Brandy', 'Tequila & Mezcal', 'Vodka',
  'Liqueurs & Choya', 'Single Malt & Pure Malt', 'Rum', 'Soju', 'Asian Highballs', 'Sake', 'Soft Beverages',
])

export type Dish = Catalog['items'][number]

export function dishPhoto(dish: Dish) {
  if (demoPhotos.has(dish.id)) return '/dishes/' + dish.id + '.jpg'
  if (photos.has(dish.id)) return '/dishes/izipizi/' + dish.id + '.webp'
}

export function isDrink(dish: Dish) {
  return drinkCategories.has(dish.category ?? '')
}

export function canOrder(dish: Dish) {
  return dish.available !== false && dish.price_rupees !== null
}

export function matchesSearch(dish: Dish, query: string) {
  const words = query.toLowerCase().trim().split(/\s+/)
  const text = [dish.name, dish.category, dish.description, ...dish.aliases, ...dish.ingredients, ...dish.attributes].join(' ').toLowerCase()
  return words.every(word => text.includes(word))
}
