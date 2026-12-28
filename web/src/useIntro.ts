import { useEffect, useReducer, useState } from 'react'
import { initialIntro, introStep, updateIntro, type IntroStep } from './introTime.ts'

export function useIntro(suspended = false) {
  const [motion] = useState(() => window.matchMedia('(prefers-reduced-motion: reduce)'))
  const [{ time, playing }, dispatch] = useReducer(updateIntro, motion.matches, initialIntro)

  useEffect(() => {
    const change = () => { if (motion.matches) dispatch('pause') }
    motion.addEventListener('change', change)
    return () => motion.removeEventListener('change', change)
  }, [motion])

  useEffect(() => {
    if (!playing || suspended) return
    let request: number | undefined
    let last: number | undefined
    function frame(now: number) {
      if (document.hidden) return
      // Sample at 30 Hz, but use actual elapsed time even when frames are dropped.
      if (last === undefined) last = now
      else if (Math.floor(now * 30 / 1000) > Math.floor(last * 30 / 1000)) {
        dispatch({ elapsed: (now - last) / 1000 })
        last = now
      }
      request = requestAnimationFrame(frame)
    }
    function visibility() {
      if (request !== undefined) cancelAnimationFrame(request)
      last = undefined
      request = document.hidden ? undefined : requestAnimationFrame(frame)
    }
    visibility()
    document.addEventListener('visibilitychange', visibility)
    return () => {
      if (request !== undefined) cancelAnimationFrame(request)
      document.removeEventListener('visibilitychange', visibility)
    }
  }, [playing, suspended])

  return {
    time, playing, step: introStep(time),
    toggle: () => dispatch('toggle'),
    select: (step: IntroStep) => dispatch({ step }),
  }
}
