import { createContext, useContext, useEffect, useRef, useState } from 'react'
import type { ComponentProps, MouseEvent } from 'react'
import Select from 'antd/es/select'
import {
  Aperture, ArrowUpRight, AudioLines, BadgeCheck, BadgeInfo, BookOpen, Columns2,
  Box, Boxes, Braces, Check, CircleAlert, CircleCheck, CircleDashed, ClipboardCheck,
  Clapperboard, CloudFog, Copy, Cpu, Database, Feather, FileText, Film, FlaskConical, FolderKanban,
  Frame, Globe, Headphones, Layers, LibraryBig, Mountain, Network, Orbit, Paintbrush, Palette,
  Pencil, ScanEye, Shapes, Sparkles, SquarePlay, SquareTerminal, Sun, Users, Video, Waypoints,
  Workflow, Wrench, X, type LucideIcon,
} from 'lucide-react'
import { comparisonLimit } from './library.ts'
import type { RecordItem, Index, Kind, Locale, Row, Route } from './library.ts'
import { hashFor, isMeasured, matchesEvidence, needsRightsReview } from './library.ts'
import { collection, findings, languages, pricing, proof, say, typeLabel } from './labels.ts'

export type Action = (change: Partial<Route>, mode?: 'push' | 'replace' | 'open') => void
export interface State {
  index: Index
  route: Route
  go: Action
  visitStart: (e: MouseEvent<HTMLAnchorElement>) => void
  saved: Set<string>
  save: (id: string) => void
  clearComparison: () => void
  language: (lang: Locale) => void
}
export const Shelf = createContext<State | null>(null)
export function useShelf() {
  const ctx = useContext(Shelf)
  if (!ctx) throw Error('Missing application context')
  return { ...ctx, lang: ctx.route.lang, t: say(ctx.route.lang) }
}

export function LanguagePicker() {
  const { lang, language, t } = useShelf()
  const label = t('Language', '界面语言', '言語')
  const current = languages.find(choice => choice.value === lang)!
  return <Select<Locale> className="language" variant="borderless" value={lang}
    onChange={language} aria-label={label} virtual={false} popupMatchSelectWidth={144}
    prefix={<Globe size={16} aria-hidden />}
    options={languages.map(({ value, label, html }) => ({ value, label: <span lang={html}>{label}</span> }))}
    labelRender={() => <span lang={current.html} title={current.label}>
      <span className="language-full">{current.label}</span>
      <span className="language-short">{current.short}</span>
    </span>} />
}

export const kindIcons: Record<Kind, LucideIcon> = {
  catalog: LibraryBig, tool: Wrench, recipe: Layers, benchmark: FlaskConical, showcase: Clapperboard, guide: BookOpen,
}
export const stageIcons: Record<string, LucideIcon> = {
  'pre-production': ClipboardCheck, 'generative-ai': Sparkles, '3d-modeling': Box, 'asset-libraries': Boxes,
  materials: Palette, environments: Mountain, characters: Users, animation: Waypoints, simulation: Orbit, vfx: CloudFog,
  '2d-animation': Pencil, cinematography: Aperture, rendering: Sun, compositing: Layers, audio: AudioLines,
  'post-production': Film, 'quality-control': ScanEye, pipeline: Workflow,
}

// Use symbols for areas of work. These are not third-party logos.
const symbols: [RegExp, LucideIcon, string][] = [
  [/blender|cycles/, Orbit, 'amber'], [/ffmpeg|encode|codec/, Film, 'jade'], [/probe|inspect|audit/, ScanEye, 'blue'],
  [/validator|check|quality/, ClipboardCheck, 'violet'], [/exr|matt?e|hdr/, Layers, 'cyan'], [/otio|time(line)?/, Frame, 'pink'],
  [/gltf|3d-model|model/, Box, 'violet'], [/speech|voice|audio/, Headphones, 'pink'], [/paint|krita/, Paintbrush, 'blue'],
  [/godot|rigid|anim/, Shapes, 'blue'], [/vdb|simulat|cloud/, CloudFog, 'cyan'], [/render|light/, Sun, 'amber'],
  [/pipeline|node/, Network, 'blue'], [/terrain|ocean|earth|map|geo/, Mountain, 'jade'], [/texture|material/, Palette, 'amber'],
  [/motion|track/, Waypoints, 'pink'], [/library/, Braces, 'blue'], [/ai-model|model-ai/, Cpu, 'blue'],
  [/asset/, Boxes, 'cyan'], [/data/, Database, 'violet'], [/film|studio|video/, Video, 'jade'], [/script/, Feather, 'pink'],
]
const otherIcons: Record<Kind, [LucideIcon, string]> = {
  catalog: [BookOpen, 'blue'], tool: [SquareTerminal, 'jade'], recipe: [Layers, 'violet'],
  benchmark: [FlaskConical, 'amber'], showcase: [SquarePlay, 'pink'], guide: [FolderKanban, 'blue'],
}
function appearance(item: RecordItem): [LucideIcon, string] {
  if (item.kind === 'catalog') {
    const hit = symbols.find(([rx]) => rx.test(item.id + ' ' + item.type))
    if (hit) return [hit[1], hit[2]]
    const stage = item.categories[0]
    if (stageIcons[stage]) return [stageIcons[stage], 'jade']
  }
  return otherIcons[item.kind]
}

export function Tile({ item }: { item: RecordItem }) {
  const [Symbol, tint] = appearance(item)
  return item.thumbnail
    ? <span className="tile thumbnail" aria-hidden><img src={'./' + item.thumbnail} loading="lazy" alt="" /></span>
    : <span className={'tile ' + tint} aria-hidden><Symbol size={24} strokeWidth={1.8} /></span>
}

export function ResourceLink({ id, ...props }: Omit<ComponentProps<'a'>, 'href' | 'id'> & { id: string }) {
  const { route, go } = useShelf()
  function visit(e: MouseEvent<HTMLAnchorElement>) {
    if (e.button !== 0 || e.metaKey || e.ctrlKey || e.altKey || e.shiftKey) return
    e.preventDefault()
    go({ detail: id }, 'open')
  }
  return <a {...props} href={hashFor({ ...route, detail: id })} onClick={visit} />
}

export function CompareButton({ item }: { item: RecordItem }) {
  const { saved, save, lang, t } = useShelf()
  const active = saved.has(item.id)
  const full = !active && saved.size >= comparisonLimit
  const label = full ? t('Compare up to 4 entries', '最多对比 4 项', '比較は4件までです')
    : active ? t('Remove from comparison', '移出对比', '比較から外す') : t('Add to comparison', '加入对比', '比較に追加')
  return <button className="compare-toggle" aria-pressed={active} disabled={full} aria-label={label + ' · ' + item.title[lang]}
    title={label} onClick={() => save(item.id)}>{active ? <Check size={18}/> : <Columns2 size={18}/>}</button>
}

export function Proof({ row, direct = false }: { row: Row; direct?: boolean }) {
  const { lang, t, route } = useShelf()
  const { evidence, verdict } = row.item
  if (needsRightsReview(row.item)) {
    return <span className="proof conditional"><CircleAlert />{t('Check rights', '需核对许可', '要許諾確認')}</span>
  }
  if (isMeasured(row.item) && verdict) {
    const Status = verdict === 'pass' ? CircleCheck : verdict === 'inconclusive' ? CircleDashed : CircleAlert
    return <span className={'proof ' + verdict}><Status />{findings[verdict][lang]}</span>
  }
  const tests = !direct && row.item.kind !== 'benchmark'
    ? row.reports.filter(report => matchesEvidence(report, route)).length : 0
  if (tests) {
    const name = route.verdict ? findings[route.verdict][lang] : ''
    const label = name
      ? t(name + (tests === 1 ? ' test' : ' tests'), '实测' + name, '検証 ' + name)
      : t(tests === 1 ? 'Test linked' : 'Tests linked', '有实测', '検証あり')
    return <span className={'proof ' + (route.verdict || 'reports')}>
      <FlaskConical />{label} · {tests}
    </span>
  }
  const Icon = { official: BadgeCheck, research: FileText, community: Users, local: FlaskConical, production: BadgeInfo }[evidence]
  return <span className={'proof ' + evidence}><Icon />{proof[evidence][lang]}</span>
}

export function Card({ row }: { row: Row }) {
  const { index, lang } = useShelf()
  const { item } = row
  return <article className="card">
    <div className="card-heading">
      <Tile item={item} />
      <div className="card-label">
        <h3><ResourceLink id={item.id} title={item.title[lang]}>{item.title[lang]}</ResourceLink></h3>
        <span className="subline">
          {['catalog', 'benchmark'].includes(item.kind) ? typeLabel(item.type, lang) : collection[item.kind][lang]}
          {item.cost ? <><i />{pricing[item.cost][lang]}</> : item.date ? <><i />{item.date}</> : null}
        </span>
      </div>
    </div>
    <CompareButton item={item} />
    <p className="card-description">{item.summary[lang]}</p>
    <div className="card-foot">
      <span className="tag">{index.categories.get(item.categories[0])?.[lang]}</span>
      <Proof row={row} />
      <ArrowUpRight className="card-arrow" size={16} />
    </div>
  </article>
}

export function CopyButton({ value, label }: { value: string; label: string }) {
  const { t } = useShelf()
  const [status, setStatus] = useState<'ready' | 'copied' | 'manual'>('ready')
  const timer = useRef<number | undefined>(undefined)
  useEffect(() => () => window.clearTimeout(timer.current), [])
  const copy = async () => {
    window.clearTimeout(timer.current)
    try {
      await navigator.clipboard.writeText(value)
      setStatus('copied')
      timer.current = window.setTimeout(() => setStatus('ready'), 1800)
    } catch {
      setStatus('manual')
    }
  }
  return <>
    <button className="copy" onClick={copy} title={label} aria-label={label}>
      {status === 'copied' ? <Check size={15} /> : <Copy size={15} />}
      <span aria-live="polite">{status === 'copied' ? t('Copied', '已复制', 'コピー済み') : label}</span>
    </button>
    {status === 'manual' && <div className="manual-copy">
      <label>{t('Select and copy this text manually', '浏览器限制了复制，请手动复制', 'テキストを選択して手動でコピーしてください')}
        <textarea readOnly autoFocus onFocus={e => e.currentTarget.select()} value={value} />
      </label>
      <button onClick={() => setStatus('ready')} aria-label={t('Close', '关闭', '閉じる')}><X size={16} /></button>
    </div>}
  </>
}
