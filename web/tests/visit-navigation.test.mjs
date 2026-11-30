import assert from 'node:assert/strict'
import test from 'node:test'
import { visitNavigation } from '../src/dining/navigation.ts'

test('active diners can reach all five destinations before placing an order', () => {
  assert.deepEqual(visitNavigation({ billSent: false, paid: false }), [
    'welcome', 'craving', 'menu', 'cart', 'order',
  ])
})

test('orders remain reachable during billing and after settlement', () => {
  assert.deepEqual(visitNavigation({ billSent: true, paid: false }), ['order', 'payment'])
  assert.deepEqual(visitNavigation({ billSent: true, paid: true }), ['order', 'review'])
})
