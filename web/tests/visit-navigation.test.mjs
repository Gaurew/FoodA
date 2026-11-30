import assert from 'node:assert/strict'
import test from 'node:test'
import { visitNavigation } from '../src/dining/navigation.ts'

test('active diners can reach all five destinations before placing an order', () => {
  assert.deepEqual(visitNavigation({ billSent: false, paid: false }), [
    'welcome', 'craving', 'menu', 'cart', 'order',
  ])
})

test('review is available while waiting for the bill and alongside payment', () => {
  assert.deepEqual(visitNavigation({ billSent: false, paid: false, requestedBill: true }), ['order', 'review'])
  assert.deepEqual(visitNavigation({ billSent: true, paid: false, requestedBill: true }), ['order', 'payment', 'review'])
  assert.deepEqual(visitNavigation({ billSent: true, paid: true }), ['order', 'review'])
})
