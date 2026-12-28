import { useLayoutEffect, useRef, type ReactNode } from 'react'
import { X } from 'lucide-react'
import type { HomeFilm } from './firstFilm.ts'
import { useShelf } from './ui.tsx'

type Props = { example: HomeFilm; onClose: () => void; children: ReactNode }

export function ExampleDialog({ example, onClose, children }: Props) {
  const { lang, t } = useShelf()
  const dialog = useRef<HTMLDialogElement>(null)
  const plane = example.name === 'plane'
  const title = example.title[lang]

  useLayoutEffect(() => {
    const el = dialog.current!
    el.showModal()
    el.querySelector('button')?.focus({ preventScroll: true })
    return () => {
      el.querySelector('video')?.pause()
      el.close()
    }
  }, [])

  useLayoutEffect(() => {
    const frame = dialog.current?.querySelector('iframe')
    if (!frame) return
    function dismiss(event: MessageEvent) {
      if (!event.source || event.source !== frame?.contentWindow || event.data !== 'avt:close-paper-plane') return
      // Local files may have opaque origins. Always require the live player window above.
      const trusted = location.protocol === 'file:'
        ? event.origin === 'null' || event.origin === 'file://'
        : event.origin === location.origin
      if (trusted) onClose()
    }
    window.addEventListener('message', dismiss)
    return () => window.removeEventListener('message', dismiss)
  }, [plane, onClose])

  return <dialog ref={dialog} aria-labelledby="example-title" className="example-dialog"
    onCancel={e => { e.preventDefault(); onClose() }}
    onClick={e => { if (e.target === e.currentTarget) onClose() }}>
    <header>
      <h2 id="example-title">{title}</h2>
      <button type="button" onClick={onClose} aria-label={t('Close', '关闭', '閉じる')}><X size={21} aria-hidden/></button>
    </header>
    <div className="example-content">{children}</div>
  </dialog>
}
