import { createElement, useLayoutEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { ArrowLeft, ChevronDown } from 'lucide-react'
import { say } from './labels.ts'
import type { Locale } from './library.ts'
import { manuals } from './manuals.ts'
import { CopyButton, useShelf } from './ui.tsx'

const title = (id: string, lang: Locale) => manuals.find(m => m.id === id)?.title[lang]

export function Topic({ id, label }: { id: string; label?: string }) {
  const { lang } = useShelf()
  const [expanded, setExpanded] = useState(false)
  const panel = useRef<HTMLDetailsElement>(null)
  useLayoutEffect(() => {
    const el = panel.current
    if (expanded && el && el.getBoundingClientRect().top > window.innerHeight / 2) {
      el.scrollIntoView({ block: 'start' })
    }
  }, [expanded])
  return <details ref={panel} className="topic" onToggle={e => setExpanded(e.currentTarget.open)}>
    <summary>{label ?? title(id, lang)}<ChevronDown size={17}/></summary>
    {expanded && <Reader key={id + '/' + lang} id={id} lang={lang}/>}
  </details>
}

type Page = { id: string; lang: Locale }

function Reader({ id, lang }: Page) {
  const [pages, setPages] = useState<Page[]>([{ id, lang }])
  const current = pages[pages.length - 1]
  const previous = pages[pages.length - 2]
  const top = useRef<HTMLDivElement>(null)
  const t = say(lang)
  const content = useMemo(() => article(current, page => setPages(list => [...list, page])), [current])
  const moved = useRef(false)
  useLayoutEffect(() => {
    if (moved.current) {
      top.current?.focus({ preventScroll: true })
      top.current?.scrollIntoView({ block: 'start' })
    }
    moved.current = true
  }, [current])
  return <div className="topic-body" ref={top} tabIndex={-1}>
    {previous && <>
      <button className="topic-back" onClick={() => setPages(pages.slice(0, -1))} type="button">
        <ArrowLeft size={16}/>{t('Back to ', '返回 ', '戻る · ')}{title(previous.id, previous.lang)}
      </button>
      <h3>{title(current.id, current.lang)}</h3>
    </>}
    <div className="topic-text" key={current.id + current.lang} lang={current.lang === 'zh' ? 'zh-CN' : current.lang}>{content}</div>
  </div>
}

// Only build-checked Markdown enters this inert template. Keep the document
// local to this reader and reuse the catalog's accessible copy controls.
function article({ id, lang }: Page, visit: (page: Page) => void) {
  const t = say(lang)
  const source = document.createElement('template')
  source.innerHTML = __AVT_ARTICLES__[lang][id]
  function draw(node: Node, key: number): ReactNode {
    if (!(node instanceof HTMLElement)) return node.textContent
    const tag = node.localName
    if (tag === 'pre') {
      const value = node.textContent.replace(/\n$/, '')
      const language = node.querySelector('code')?.className.replace(/^language-/, '')
      return <div className="snippet" key={key}>
        <div className="snippet-head">{language}<CopyButton value={value} label={t('Copy', '复制', 'コピー')}/></div>
        <pre tabIndex={0}><code>{value}</code></pre>
      </div>
    }
    // Table structure cannot contain the newlines inserted by Markdown.
    const children = /^(table|thead|tbody|tr)$/.test(tag)
      ? Array.from(node.children, draw) : Array.from(node.childNodes, draw)
    if (tag === 'a') {
      const raw = node.getAttribute('href') ?? ''
      const target = /^(?:\.\/(en|ja|zh)\.html)?#([a-z0-9-]+)$/.exec(raw)
      if (target) {
        const page = { id: target[2], lang: (target[1] as Locale) || lang }
        return <button key={key} type="button" className="topic-link" onClick={() => visit(page)}>{children}</button>
      }
      // The build resolves links relative to manuals/, one level below index.html.
      let href = raw.replace(/^\.\.\//, './')
      const path = node.dataset.checkout
      if (location.protocol === 'file:' && path && path.split('/').every(part =>
        part && !part.startsWith('.') && !/[:?\\]|%(?:25|2e|2f|5c)/i.test(part))) href = '../' + path
      return <a key={key} href={href} target="_blank" rel="noopener noreferrer">{children}</a>
    }
    if (tag === 'table') return <div key={key} className="topic-table" tabIndex={0} role="region"
      aria-label={t('Reference table', '参考表格', '参照表')}><table>{children}</table></div>
    if (tag === 'br' || tag === 'hr') return createElement(tag, { key })
    const style = node.style.textAlign === 'right' ? { textAlign: 'right' } : undefined
    return createElement(tag, { key, style }, children)
  }
  return Array.from(source.content.childNodes, draw)
}
