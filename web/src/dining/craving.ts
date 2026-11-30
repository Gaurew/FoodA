import { canOrder, isDrink, type Dish } from './menuPresentation'
import { money } from './order'

export const dietaryConcern = /\b(allerg\w*|celiac|coeliac|cross.contact|(?:gluten|nut|dairy|shellfish|peanut)[ -]free)\b|एलर्जी|एलर्जिक/i

const stopWords = new Set([
  'what', 'about', 'like', 'want', 'have', 'this', 'that', 'with', 'your', 'does', 'something', 'menu',
  'can', 'the', 'for', 'you', 'and', 'some', 'any', 'one', 'two', 'how', 'much', 'cost', 'price',
  'tell', 'more', 'show', 'find', 'need', 'there', 'please', 'would', 'could', 'dish', 'drink', 'food',
])

type Reply = { text: string; dishes: Dish[] }

function menuDetails(dish: Dish) {
  return [
    dish.description || (dish.ingredients.length ? 'The menu lists ' + dish.ingredients.join(', ') + '.' : ''),
    dish.portion ? dish.portion + '.' : '',
  ].filter(Boolean).join(' ')
}

export function answerCraving(text: string, menu: Dish[], previousDish?: Dish): Reply {
  if (dietaryConcern.test(text)) {
    return { text: 'Please ask restaurant staff to verify ingredients and cross-contact before ordering. The published menu has limited information.', dishes: [] }
  }

  const query = text.toLowerCase()
  const tokens: string[] = query.match(/[\p{L}\p{N}]+/gu) ?? []
  const terms = [...new Set(tokens.filter(word => !stopWords.has(word) && word.length > 1))]
  const drinks = /\b(?:drinks?|beverages?|something to drink|peene ke liye)\b|ड्रिंक्स?|पीने के लिए|पीने का मन/i.test(text)
  const nonVegetarian = /\b(?:non[ -]?veg(?:etarian)?|apart from veg)\b|नॉन[ -]?वेज|मांसाहारी/i.test(text)
  const vegetarian = !nonVegetarian && (tokens.includes('vegetarian') || tokens.includes('veg'))
  const noChicken = /\b(?:no|without|avoid)\s+chicken\b|\bchicken\s+nahi\b/i.test(text)
  const priceQuestion = /\b(price|cost|how much|kitna|kitne|keemat)\b/i.test(text)
  const contextual = previousDish && (priceQuestion || /\b(it|that|this|uska|more)\b/i.test(text))
  const normalizedQuery = ' ' + tokens.join(' ') + ' '
  const eligible = menu.filter(dish =>
    (!drinks || isDrink(dish)) &&
    (!nonVegetarian || drinks || (dish.category !== 'Izi Deals' && !isDrink(dish)
      && !dish.attributes.some(attribute => attribute === 'vegetarian' || attribute === 'vegan')
      && /\b(chicken|duck|pork|lamb|buff|beef|fish|prawns?|shrimp|calamari)\b/i.test([dish.name, ...dish.ingredients].join(' ')))) &&
    (!vegetarian || dish.attributes.some(attribute => attribute === 'vegetarian' || attribute === 'vegan')) &&
    (!noChicken || ![dish.name, dish.description, ...dish.ingredients].join(' ').toLowerCase().includes('chicken'))
  )
  const ranked = eligible.map(dish => {
    const name = dish.name.toLowerCase()
    const aliases = [name, ...dish.aliases.map(alias => alias.toLowerCase())]
    const exact = aliases.some(alias => {
      const aliasTokens = alias.match(/[\p{L}\p{N}]+/gu)
      return aliasTokens && normalizedQuery.includes(' ' + aliasTokens.join(' ') + ' ')
    })
    const keywords = [name, dish.description, dish.category, ...dish.attributes, ...dish.ingredients].join(' ').toLowerCase()
    const score = terms.reduce((sum, word) => sum + (keywords.includes(word) ? 1 : 0), 0)
    return { dish, exact, score: score + (exact ? 100 : 0) }
  }).filter(match => match.score > 0).sort((a, b) => b.score - a.score)

  const exact = ranked.filter(match => match.exact)
  if (exact.length > 1 && exact[0].score === exact[1].score) {
    return { text: 'I found a few dishes that match. Which one did you mean?', dishes: exact.slice(0, 3).map(match => match.dish) }
  }

  const named = exact[0]?.dish ?? (contextual && eligible.includes(previousDish) && !ranked.length ? previousDish : undefined)
  if (named) {
    const modifier = named.modifiers.find(choice => choice.label.toLowerCase().split(/\s+/).some(word => word.length > 3 && tokens.includes(word)))
    if (priceQuestion && modifier) {
      const price = Number(modifier.price_rupees)
      return { text: `${modifier.label} is ${price ? '+' + money(price) : 'included'} on the published menu for ${named.name}.`, dishes: [named] }
    }
    const price = named.price_rupees === null ? 'Ask staff for the price.' : `The menu lists it at ${money(Number(named.price_rupees))}.`
    const details = menuDetails(named) || 'The menu lists this item without a description.'
    const availability = named.available === false ? ' It’s marked sold out.' : ''
    return { text: `${named.name}. ${priceQuestion ? price : details}${availability}`, dishes: [named] }
  }

  const matches = ranked.length ? ranked.map(match => match.dish) : drinks || nonVegetarian ? eligible : []
  const suggestions = matches.filter(canOrder).slice(0, 3)
  return suggestions.length
    ? { text: 'Here are a few menu matches. I’ve included what the menu says about each one.', dishes: suggestions }
    : { text: 'I couldn’t find a clear match. Try a dish name, an ingredient, or a preference like “crispy vegetarian”.', dishes: [] }
}
