import { collection, languages, platformLabel, typeLabel } from './labels.ts'

export type Locale = 'en' | 'zh' | 'ja'
export type Localized = Record<Locale, string>
export const kinds = ['catalog', 'tool', 'recipe', 'benchmark', 'showcase', 'guide'] as const
export type Kind = typeof kinds[number]
export const evidence = ['research', 'official', 'community', 'local', 'production'] as const
export type Evidence = typeof evidence[number]
export const costs = ['free', 'paid', 'mixed', 'unknown'] as const
export type Cost = typeof costs[number]
export const verdicts = ['pass', 'conditional', 'fail', 'inconclusive'] as const
export type Verdict = typeof verdicts[number]

export interface RecordItem {
  id: string
  kind: Kind
  type: string
  title: Localized
  summary: Localized
  categories: string[]
  tags: string[]
  evidence: Evidence
  links: { label: string; url: string }[]
  related: string[]
  sections: { heading: Localized; body: Localized; code?: string }[]
  license?: string
  cost?: Cost
  platforms?: string[]
  version?: string
  date?: string
  thumbnail?: string
  download?: { url: string; bytes: number; sha256: string }
  entry?: string
  verdict?: Verdict
  command?: string
}

export interface Library {
  version: 1
  categories: { id: string; title: Localized }[]
  items: RecordItem[]
}

export interface Filters {
  q: string
  kind: Kind | ''
  category: string
  type: string
  cost: Cost | ''
  platform: string
  evidence: Evidence | ''
  verdict: Verdict | ''
  saved: boolean
}

export interface Route extends Filters {
  detail: string
  lang: Locale
  page: number
  view: 'grid' | 'list'
}

export const filters: Filters = { q: '', kind: '', category: '', type: '', cost: '', platform: '', evidence: '', verdict: '', saved: false }
export const initial: Route = { ...filters, detail: '', lang: 'en', page: 1, view: 'grid' }
export const pageSize = 24
export const repoURL = 'https://github.com/leechen298/agent-video-toolkit'

// The export checks each file against the repository. Reject ambiguous paths again
// before resolving them against the local copy or linking to the main branch.
export function entryURL(entry: string | undefined, offline: boolean) {
  if (!entry) return undefined
  const parts = entry.split('/')
  if (parts.some(p => !p || p.startsWith('.') || /[:\\\x00-\x1f\x7f]|%[\da-f]{2}/i.test(p))) return undefined
  const path = parts.map(encodeURIComponent).join('/')
  return (offline ? '../' : repoURL + '/blob/main/') + path
}

// Browser tools are explicitly reviewed and bundled. Catalog paths can never
// cause an arbitrary program or local page to appear in the published site.
export const reviewPage = 'tools/video-review/index.html'
export function bundledTool(item: Pick<RecordItem, 'id' | 'entry' | 'kind'>) {
  return item.id === 'video-review' && item.kind === 'tool' && item.entry === reviewPage
    ? './' + reviewPage : undefined
}

export function reviewURL(item: Pick<RecordItem, 'id' | 'entry' | 'kind'>, lang: Locale) {
  const url = bundledTool(item)
  return url && url + '?lang=' + lang
}

export function exportLibrary(book: Library) {
  const {version, categories, items} = book
  return new Blob([JSON.stringify({version, categories, items}) + '\n'], {type: 'application/json'})
}

export const isMeasured = (item: RecordItem) =>
  item.kind === 'benchmark' && (item.evidence === 'local' || item.evidence === 'production')

export const needsRightsReview = (item: RecordItem) => item.tags.includes('manual-review')

// Tags are search aliases, not translated fields. Keep international names
// visible everywhere. Unmarked Han aliases are curated in Chinese.
export function visibleTags(tags: string[], lang: Locale) {
  return tags.filter(tag => {
    if (/[\p{Script=Hiragana}\p{Script=Katakana}]/u.test(tag)) return lang === 'ja'
    if (/\p{Script=Han}/u.test(tag)) return lang === 'zh'
    return true
  })
}

// The public chapter number is part of the English title. Preserve export order
// within ties and append unnumbered guides rather than inventing a chapter number.
const chapter = (item: RecordItem) => Number(item.title.en.match(/^\s*(\d+)\s*·/)?.[1] ?? Infinity)

function only<T extends string>(allowed: readonly T[], value: string | null): T | '' {
  return allowed.find(k => k === value) ?? ''
}

export function readLanguage(value: string | null, fallback: Locale = 'en'): Locale {
  return languages.find(lang => value === lang.value || value === lang.html)?.value ?? fallback
}

export function routeFromHash(hash: string, fallback: Locale = 'en'): Route {
  const [path, query] = hash.split('?')
  const param = new URLSearchParams(query)
  const page = Number(param.get('page'))
  return {
    detail: path.startsWith('#/item/') ? path.slice(7) : '',
    q: (param.get('q') || '').slice(0, 200),
    kind: only(kinds, param.get('kind')),
    type: param.get('type') || '',
    category: param.get('category') || '',
    platform: param.get('platform') || '',
    cost: only(costs, param.get('cost')),
    evidence: only(evidence, param.get('evidence')),
    verdict: only(verdicts, param.get('verdict')),
    saved: param.get('saved') === '1',
    lang: readLanguage(param.get('lang'), fallback),
    view: param.get('view') === 'list' ? 'list' : 'grid',
    page: Number.isSafeInteger(page) && page > 0 ? page : 1,
  }
}

export function hashFor(route: Route): string {
  const param = new URLSearchParams()
  for (const key of Object.keys(initial) as (keyof Route)[]) {
    if (key === 'detail' || (route[key] === initial[key] && key !== 'lang')) continue
    param.set(key, key === 'saved' ? '1' : String(route[key]))
  }
  return (route.detail ? '#/item/' + route.detail : '#/browse') + '?' + param.toString()
}

const fold = (text: string) => text.normalize('NFKC').toLowerCase().replace(/\s+/g, ' ').trim()
const words = (text: string) => fold(text).split(' ').filter(Boolean)

export type Index = ReturnType<typeof makeIndex>

// Older offline exports may lack translations. Keep fallbacks in the view
// model only, never altering the source object used for canonical JSON export.
function displayText(text: Localized): Localized {
  if (text.zh && text.ja) return text
  return { en: text.en, zh: text.zh || text.en, ja: text.ja || text.en }
}

export function makeIndex(book: Library) {
  const categories = new Map(book.categories.map(c => [c.id, displayText(c.title)]))
  const items = book.items.map(item => ({
    ...item, title: displayText(item.title), summary: displayText(item.summary),
    sections: item.sections.map(s => ({ ...s, heading: displayText(s.heading), body: displayText(s.body) })),
  }))
  const byId = new Map(items.map(x => [x.id, x]))
  const edges = new Map(items.map(x => [x.id, new Set(x.related)]))
  for (const row of items) for (const id of row.related) edges.get(id)?.add(row.id)
  const linked = (row: RecordItem) => [...(edges.get(row.id) || [])]
    .map(id => byId.get(id)).filter((item): item is RecordItem => !!item)
  const rows = items.map(item => {
    const relations = linked(item)
    const reports = relations.filter(isMeasured)
    // A comparison may link two tests with opposite results. Never assign one
    // test's conclusion to the other, even when both relate to the same asset.
    const context = item.kind === 'benchmark' ? [item] : [item, ...reports]
    const title = fold(Object.values(item.title).join(' '))
    const keys = fold([item.id, item.type, item.kind, ...Object.values(collection[item.kind]),
      ...languages.map(l => typeLabel(item.type, l.value)), ...item.tags].join(' '))
    const description = fold([
      ...Object.values(item.summary), item.license, item.version, item.command,
      ...(item.platforms || []).flatMap(p => languages.map(l => platformLabel(p, l.value))),
      ...item.categories.flatMap(id => [id, ...Object.values(categories.get(id) || {})]),
      ...item.links.map(link => link.label), ...item.sections.flatMap(s => [...Object.values(s.heading), ...Object.values(s.body), s.code]),
    ].join(' '))
    return { item, title, keys, description, reports, relations, context }
  })
  // Keep the overview varied without hand-maintaining a second list of featured resources.
  const lanes = new Map<string, string[]>()
  for (const { item } of rows) {
    const lane = item.kind === 'catalog' ? 'catalog/' + item.type : item.kind
    if (!lanes.has(lane)) lanes.set(lane, [])
    lanes.get(lane)!.push(item.id)
  }
  const preferred = ['catalog/software', 'tool', 'catalog/model', 'recipe', 'benchmark', 'guide', 'showcase']
  const guides = items.filter(item => item.kind === 'guide').sort((a, b) => chapter(a) - chapter(b))
  if (guides.length) lanes.set('guide', guides.map(g => g.id))
  const order = [...new Set([...preferred, ...lanes.keys()])]
  const rank = new Map<string, number>()
  const browseRank = new Map<string, number>()
  const illustrated = new Set(rows.filter(({ item, reports }) => item.kind === 'catalog'
    && item.thumbnail && reports.length && !needsRightsReview(item)).map(row => row.item.id))
  order.forEach((lane, index) => {
    const ids = lanes.get(lane) || []
    ids.forEach((id, i) => rank.set(id, i * order.length + index))
    // Only reorder within each type. Text searches retain the original relevance tie-breaker.
    const browse = [...ids].sort((a, b) => Number(illustrated.has(b)) - Number(illustrated.has(a)))
    browse.forEach((id, i) => browseRank.set(id, i * order.length + index))
  })
  const platforms = [...new Set(book.items.flatMap(x => x.platforms || []))].sort()
  const types = [...new Set(book.items.map(x => x.type))].sort()
  const previews = items.filter(x => isMeasured(x) && x.thumbnail)
  return {
    categories, rows, platforms, types, previews, rank, browseRank, guides,
    byId: new Map(rows.map(row => [row.item.id, row])),
  }
}

export type Row = Index['rows'][number]

export const comparisonLimit = 4
export function compareRows(index: Index, saved: Set<string>, selected: string[]) {
  return [...new Set(selected)].filter(id => saved.has(id)).map(id => index.byId.get(id))
    .filter((row): row is Row => !!row).slice(0, comparisonLimit)
}

// Keep results scoped to individual tests. A benchmark only reports its own verdict.
export function compareTests(row: Row) {
  const priority = { fail: 0, conditional: 1, inconclusive: 2, pass: 3 }
  const order = (test: RecordItem) => test.verdict ? priority[test.verdict] : 4
  return row.context.filter(isMeasured).sort((a, b) => order(a) - order(b))
}

export function scopeSection(item: RecordItem) {
  return item.sections.find(s => /边界|范围|限制/.test(s.heading.zh)
    || /制約|適用範囲|検証範囲|限界/.test(s.heading.ja)
    || /\b(limits?|limitations?|scope|caveats?)\b/i.test(s.heading.en))
}

export function matchesEvidence(item: RecordItem, f: Filters) {
  return (!f.evidence || f.evidence === item.evidence)
    && (!f.verdict || (isMeasured(item) && f.verdict === item.verdict))
}

function matches(row: Row, f: Filters, saved: Set<string>) {
  const { item, context } = row
  return (!f.saved || saved.has(item.id))
    && (!f.kind || item.kind === f.kind)
    && (!f.category || item.categories.includes(f.category))
    && (!f.type || item.type === f.type)
    && (!f.cost || item.cost === f.cost)
    && (!f.platform || item.platforms?.includes(f.platform))
    && context.some(x => matchesEvidence(x, f))
}

function score(row: Row, tokens: string[]) {
  let points = 0
  for (const token of tokens) {
    if (row.item.id === token || Object.values(row.item.title).some(t => fold(t) === token)) points += 10
    else if (row.title.includes(token)) points += 5
    else if (row.keys.includes(token)) points += 3
    else if (row.description.includes(token)) points++
    else return -1
  }
  return points
}

export function suggestions(index: Index, f: Filters, saved: Set<string>, terms: string[]) {
  const eligible = index.rows.filter(row => matches(row, f, saved))
  const results: string[] = []
  for (const term of terms) {
    const tokens = words(term)
    if (eligible.some(row => score(row, tokens) >= 0)) results.push(term)
    if (results.length === 4) break
  }
  return results
}

export function selectRows(index: Index, f: Filters, saved: Set<string>): Row[] {
  const tokens = words(f.q)
  const order = f.kind === 'guide' || tokens.length ? index.rank
    : f.saved ? new Map([...saved].map((id, i) => [id, i])) : index.browseRank
  return index.rows.filter(row => matches(row, f, saved))
    .map(row => ({ row, score: score(row, tokens), rank: order.get(row.item.id)! }))
    .filter(hit => hit.score >= 0)
    .sort((a, b) => (f.kind === 'guide' ? 0 : b.score - a.score) || a.rank - b.rank)
    .map(({ row }) => row)
}

export function counts(rows: Row[]) {
  const result = new Map<string, number>()
  result.set('', rows.length)
  for (const { item } of rows) {
    for (const k of [item.kind, ...item.categories]) result.set(k, (result.get(k) || 0) + 1)
  }
  return result
}

export function pageSlice(rows: Row[], requested: number) {
  const page = Math.max(1, Math.min(Math.ceil(rows.length / pageSize), requested))
  return { page, visible: rows.slice((page - 1) * pageSize, page * pageSize) }
}

export function readSaved(value: string | null, index: Index) {
  let parsed: unknown
  try { parsed = JSON.parse(value || '[]') } catch { parsed = [] }
  const known = Array.isArray(parsed) ? parsed.filter(k => index.byId.has(k)) : []
  return new Set<string>(known)
}
