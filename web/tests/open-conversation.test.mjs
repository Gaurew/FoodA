import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import vm from 'node:vm'

const source = readFileSync(new URL('../src/dining/voice/conversation-processor.js', import.meta.url), 'utf8')
const sampleRate = 48_000
const frameSize = 128

function worklet() {
  let Processor
  const utterances = []
  vm.runInNewContext(source, {
    sampleRate,
    AudioWorkletProcessor: class {
      port = { postMessage: utterance => utterances.push(utterance) }
    },
    registerProcessor: (_name, implementation) => { Processor = implementation },
  })
  const processor = new Processor()
  return {
    utterances,
    command: data => processor.port.onmessage({ data }),
    listen: (live = false) => processor.port.onmessage({ data: live ? 'listen-live' : 'listen' }),
    feed(value, seconds) {
      const frame = new Float32Array(frameSize).fill(value)
      for (let samples = 0; samples < sampleRate * seconds; samples += frameSize) {
        processor.process([[frame]])
      }
    },
  }
}

test('silence and a short sound never become a turn', () => {
  const input = worklet()
  input.listen()
  input.feed(0, 15)
  input.feed(0.04, 0.06)
  input.feed(0, 1)
  assert.equal(input.utterances.length, 0)
})

test('a pause sends one turn, then the open mic can listen for another after playback', () => {
  const input = worklet()
  input.listen()
  input.feed(0, 3)
  input.feed(0.04, 0.35)
  input.feed(0, 1.2)
  input.feed(0.04, 0.35)
  assert.equal(input.utterances.length, 0)
  input.feed(0, 1.4)
  assert.equal(input.utterances.length, 1)
  const first = input.utterances[0]
  assert.equal(first[0], 0)
  assert.ok(first.length >= sampleRate * 2.2 && first.length <= sampleRate * 2.5)

  input.feed(0.04, 2)
  input.feed(0, 1)
  assert.equal(input.utterances.length, 1)

  input.listen()
  input.feed(0.04, 0.45)
  input.feed(0, 1.4)
  assert.equal(input.utterances.length, 2)
})

test('sustained audio is capped at one bounded utterance', () => {
  const input = worklet()
  input.listen()
  input.feed(0.04, 20)
  assert.equal(input.utterances.length, 1)
  assert.ok(input.utterances[0].length <= sampleRate * 18 + frameSize)
})

test('the open mic stays armed through prolonged quiet', () => {
  const input = worklet()
  input.listen()
  input.feed(0, 90)
  assert.equal(input.utterances.length, 0)
  input.feed(0.04, 0.45)
  input.feed(0, 1.4)
  assert.equal(input.utterances.length, 1)
})

test('captions get speech frames before the complete turn and silence sends nothing', () => {
  const input = worklet()
  input.listen(true)
  input.feed(0, 5)
  assert.equal(input.utterances.length, 0)
  input.feed(0.04, 0.55)
  assert.ok(input.utterances.length > 0)
  assert.ok(input.utterances.every(message => message.preview))
  input.feed(0, 1.4)
  const complete = input.utterances.at(-1)
  assert.ok(complete.length > sampleRate * 0.55)
  assert.equal(input.utterances.filter(message => !message.preview).length, 1)
})

test('speech cuts playback before endpointing and keeps the start of the new turn', () => {
  const input = worklet()
  input.listen(true)
  input.command('playback-started')
  input.feed(0.018, 2)
  input.feed(0.06, 0.06)
  input.feed(0, 0.2)
  assert.equal(input.utterances.length, 0)

  input.feed(0.04, 0.17)
  input.feed(0.008, 0.035)
  input.feed(0.045, 0.16)
  assert.equal(input.utterances[0]?.interrupt, true)
  assert.ok(input.utterances.slice(1).every(message => message.preview))

  input.command('playback-ended')
  input.feed(0.02, 0.25)
  input.feed(0, 1.4)
  const complete = input.utterances.at(-1)
  assert.equal(input.utterances.filter(message => message.interrupt).length, 1)
  assert.ok(complete.includes(new Float32Array([0.04])[0]))
  assert.ok(complete.includes(new Float32Array([0.02])[0]))
})

test('playback ending normally restores the standard threshold', () => {
  const input = worklet()
  input.listen()
  input.command('playback-started')
  input.feed(0.018, 1)
  assert.equal(input.utterances.length, 0)
  input.command('playback-ended')
  input.feed(0, 0.16)
  input.feed(0.018, 0.45)
  input.feed(0, 1.4)
  assert.equal(input.utterances.length, 1)
  assert.ok(input.utterances[0].length >= sampleRate * 0.45)
})

test('the first utterance excludes the unconfirmed tail of the welcome', () => {
  const input = worklet()
  input.listen(true)
  input.command('playback-started')
  input.feed(0.035, 0.2)
  input.command('playback-ended')
  input.feed(0, 1.4)
  assert.equal(input.utterances.length, 0)

  input.feed(0.019, 0.45)
  input.feed(0, 1.4)
  const complete = input.utterances.filter(message => !message.preview)
  assert.equal(complete.length, 1)
  assert.ok(complete[0].includes(Math.fround(0.019)))
  assert.ok(!complete[0].includes(Math.fround(0.035)))
})

test('speaker pickup during the welcome neither interrupts nor submits a diner turn', () => {
  const input = worklet()
  input.listen()
  input.command('playback-started')
  input.feed(0.035, 0.36)
  input.feed(0, 0.1)
  input.feed(0.065, 0.27)
  input.feed(0, 1.4)
  assert.equal(input.utterances.length, 0)
  input.command('playback-ended')
  input.feed(0.023, 0.22)
  input.feed(0, 1.4)
  assert.equal(input.utterances.length, 0)

  input.feed(0.019, 0.45)
  input.feed(0, 1.4)
  assert.equal(input.utterances.length, 1)
})
