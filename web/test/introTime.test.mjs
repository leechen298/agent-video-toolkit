import assert from 'node:assert/strict'
import { test } from 'node:test'
import { initialIntro, introStep, updateIntro } from '../src/introTime.ts'

test('intro chapters switch at five and ten seconds and keep the sunset at the end', () => {
  assert.deepEqual([0, 4.999, 5, 9.999, 10, 15].map(introStep), [0, 0, 1, 1, 2, 2])
})

test('autoplay advances by elapsed seconds, pauses, resumes and stops until replay', () => {
  const start = initialIntro(false)
  assert.deepEqual(start, { time: 0, playing: true })
  const middle = updateIntro(start, { elapsed: 5.75 })
  const paused = updateIntro(middle, 'toggle')
  assert.deepEqual(paused, { time: 5.75, playing: false })
  assert.deepEqual(updateIntro(paused, { elapsed: 30 }), paused)
  const resumed = updateIntro(paused, 'toggle')
  assert.deepEqual(resumed, middle)
  for (const elapsed of [9.25, 12]) {
    const end = updateIntro(resumed, { elapsed })
    assert.deepEqual(end, { time: 15, playing: false })
    assert.deepEqual(updateIntro(end, { elapsed: 1 }), end)
    assert.deepEqual(updateIntro(end, 'toggle'), start)
  }
})

test('reduced motion opens on a still, allows manual playback and can pause without rewinding', () => {
  const still = initialIntro(true)
  assert.deepEqual(still, { time: 1, playing: false })
  const running = updateIntro(still, 'toggle')
  assert.deepEqual(running, { time: 1, playing: true })
  assert.deepEqual(updateIntro(running, 'pause'), still)
  assert.deepEqual(updateIntro(still, 'pause'), still)
})

test('chapter selection preserves playback, including after the end', () => {
  const end = updateIntro(initialIntro(false), { elapsed: 15 })
  for (const state of [initialIntro(false), initialIntro(true), end]) {
    for (const step of [0, 1, 2]) {
      const selected = updateIntro(state, { step })
      assert.equal(selected.playing, state.playing)
      assert.equal(introStep(selected.time), step)
      assert.equal(selected.time, [1, 6.3, 11.8][step])
    }
  }
})
