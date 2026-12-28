export type IntroStep = 0 | 1 | 2
const stills = [1, 6.3, 11.8] as const
const duration = 15

type Playback = { time: number; playing: boolean }
type Action = 'toggle' | 'pause' | { step: IntroStep } | { elapsed: number }

export function introStep(time: number): IntroStep {
  return time < 5 ? 0 : time < 10 ? 1 : 2
}

export function initialIntro(reduced: boolean): Playback {
  return { time: reduced ? stills[0] : 0, playing: !reduced }
}

export function updateIntro(state: Playback, action: Action): Playback {
  if (action === 'pause') return { ...state, playing: false }
  if (action === 'toggle') return { time: state.time === duration ? 0 : state.time, playing: !state.playing }
  if ('step' in action) return { ...state, time: stills[action.step] }
  if (!state.playing) return state
  const time = Math.min(duration, state.time + action.elapsed)
  return { time, playing: time < duration }
}
