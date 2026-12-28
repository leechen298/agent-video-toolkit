import assert from 'node:assert/strict'
import { test } from 'node:test'
import { execFileSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import {
  bundledTool, compareRows, compareTests, entryURL, exportLibrary, filters, makeIndex, needsRightsReview, scopeSection, selectRows,
} from '../src/library.ts'
import { licenseLabel, typeLabel } from '../src/labels.ts'

const book = JSON.parse(execFileSync(process.env.PYTHON || 'python3', ['-B', 'avt', 'export'], {
  cwd: new URL('../../', import.meta.url), encoding: 'utf8', maxBuffer: 32 * 1024 * 1024,
}))
const index = makeIndex(book)

test('look development connects symptoms to recipes without granting approval to assets', () => {
  const diagnosis = index.byId.get('material-lookdev')
  for (const q of ['塑料感', 'plastic look', '質感の診断']) {
    assert.equal(selectRows(index, { ...filters, q })[0], diagnosis)
  }
  const related = new Set(diagnosis.relations.map(item => item.id))
  for (const id of ['hard-surface-lookdev', 'model-shot-fit', 'facade-depth', 'water-contact',
    'terrain-relief', 'vegetation-motion', 'cloud-depth', 'lava-crust', 'ice-parallax']) {
    assert.ok(related.has(id), id)
  }
  for (const id of ['model-audition', 'frame-compare', 'contact-check']) {
    assert.ok(related.has(id), id)
    assert.ok(index.byId.get(id).reports.some(r => r.id === id + '-test'))
  }
  for (const id of ['geo-mola-megdr', 'nasa-europa-double-ridges']) {
    const row = index.byId.get(id)
    assert.equal(needsRightsReview(row.item), true)
    assert.equal(row.item.download, undefined)
    assert.ok(row.relations.some(r => r.id === 'ice-parallax'))
  }
})

test('the published index uses real translations in titles, summaries and guide sections', () => {
  const all = [...book.categories.map(c => c.title), ...book.items.flatMap(item =>
    [item.title, item.summary, ...item.sections.flatMap(section => [section.heading, section.body])])]
  for (const label of all) assert.ok(['en', 'zh', 'ja'].every(lang => label[lang]?.trim()))
  for (const word of ['街路灯', '街灯', 'Street lamp', 'ＫＴＸ２', '街路灯 KTX2 street 街灯']) {
    assert.ok(selectRows(index, { ...filters, q: word }).some(r => r.item.id === 'tevy-street-lamp'))
  }
})

test('the download contains only canonical data, independent of local browsing state', async () => {
  const blob = exportLibrary({ ...book, comparison: ['example'], history: 'query', lang: 'zh' })
  assert.equal(blob.type, 'application/json')
  assert.deepEqual(JSON.parse(await blob.text()), book)
})

test('only the approved standalone browser tool gets a launch link', () => {
  const tool = {id: 'video-review', kind: 'tool', entry: 'tools/video-review/index.html'}
  const path = bundledTool(tool)
  assert.equal(path, './tools/video-review/index.html')
  assert.equal(new URL(path, 'file:///folder/docs/index.html').pathname, '/folder/docs/' + tool.entry)
  assert.equal(new URL(path, 'https://example.org/library/').pathname, '/library/' + tool.entry)
  for (const change of [{id:'fake'}, {kind:'catalog'}, {entry:'tools/other/try.html'}, {entry:undefined}]) {
    assert.equal(bundledTool({...tool, ...change}), undefined)
  }
})

test('all exported types have distinct English, Chinese and Japanese labels', () => {
  for (const lang of ['en', 'zh', 'ja']) {
    const labels = index.types.map(id => typeLabel(id, lang))
    assert.ok(labels.every(s => s && s !== '其他类型' && s !== 'その他' && !/^[a-z]+(-[a-z]+)+$/.test(s)))
    assert.equal(new Set(labels).size, index.types.length)
  }
  for (const id of ['quality-control', 'format-test']) assert.notEqual(typeLabel(id, 'zh'), '其他类型')
})

test('the reading order is independent of text-match score and file order', () => {
  const guides = book.items.filter(item => item.kind === 'guide')
  assert.ok(guides.length > 1)
  const reverse = makeIndex({ ...book, items: [...book.items].reverse() })
  const ordered = reverse.guides.map(item => item.id)
  for (const lang of ['en', 'zh', 'ja']) {
    const numbers = reverse.guides.map(item => Number.parseInt(item.title[lang], 10))
    assert.deepEqual(numbers, numbers.map((_, i) => i + 1))
  }
  const rows = selectRows(reverse, { ...filters, kind: 'guide', q: '制作' })
  assert.ok(rows.length > 1)
  assert.deepEqual(rows.map(r => r.item.id), ordered.filter(id => rows.some(r => r.item.id === id)))
})

test('only distinct, current entries participate in a comparison, at most four', () => {
  const keys = book.items.slice(0, 6).map(x => x.id)
  const saved = new Set(keys.slice(0, 5))
  const ids = selection => compareRows(index, saved, selection).map(row => row.item.id)
  assert.deepEqual(ids([]), [])
  assert.deepEqual(ids(['gone', keys[5]]), [])
  assert.deepEqual(ids([keys[1], keys[0], ...keys]), [keys[1], keys[0], keys[2], keys[3]])
  saved.delete(keys[0])
  assert.deepEqual(ids(keys), keys.slice(1, 5))
  const reversed = new Set([...saved].reverse())
  assert.deepEqual(compareRows(index, reversed, [...reversed]).map(r => r.item.id), [...reversed])
})

test('a tested model with a preview comes first in its lane only when browsing', () => {
  const all = selectRows(index, filters)
  const first = all.find(row => row.item.kind === 'catalog' && row.item.type === 'model')
  assert.ok(first.item.thumbnail && first.reports.length)
  assert.equal(needsRightsReview(first.item), false)
  assert.equal(all.length, index.rows.length)
  assert.deepEqual(all.slice(0, 7).map(r => r.item.kind),
    ['catalog', 'tool', 'catalog', 'recipe', 'benchmark', 'guide', 'showcase'])
  const restricted = all.find(row => row.item.type === 'model' && needsRightsReview(row.item))
  assert.equal(selectRows(index, { ...filters, q: restricted.item.id })[0], restricted)
})

test('manual review applies to the marked entry, including showcases, not all its neighbors', () => {
  const flagged = book.items.filter(x => x.tags.includes('manual-review'))
  assert.ok(flagged.some(x => x.kind === 'showcase'))
  assert.ok(flagged.some(x => x.kind === 'catalog'))
  assert.deepEqual(book.items.filter(needsRightsReview), flagged)
  assert.equal(needsRightsReview(index.byId.get('blender').item), false)
  assert.equal(licenseLabel('CC BY · Check source for version', 'zh'), 'CC BY · 版本需查阅原始条款')
  assert.equal(licenseLabel('Check source', 'en'), 'Check source')
})

test('the offline checkout and a hosted project subpath resolve the same local assets', () => {
  const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8')
  const assets = [...html.matchAll(/(?:src|href)="([^"]+)"/g)].map(match => match[1])
  assert.ok(assets.includes('./assets/library.js') && assets.includes('./assets/app.js'))
  assert.doesNotMatch(html, /<script[^>]*\btype="module"/)
  for (const item of book.items) {
    if (item.thumbnail) assets.push('./' + item.thumbnail)
    if (item.entry) {
      const href = entryURL(item.entry, true)
      assert.ok(href)
      const resolved = new URL(href, 'file:///project/docs/index.html')
      assert.equal(decodeURIComponent(resolved.pathname), '/project/' + item.entry)
    }
  }
  for (const path of assets) {
    assert.match(path, /^\.\/(assets|benchmarks\/images)\//)
    assert.equal(new URL(path, 'file:///project/docs/index.html').href, 'file:///project/docs/' + path.slice(2))
    const hosted = 'https://example.com/agent-video-toolkit/'
    assert.equal(new URL(path, hosted).href, hosted + path.slice(2))
  }
})

test('preserve a linked failure and its limits alongside a scoped success', () => {
  const item = index.byId.get('blender').item
  const report = (id, evidence, verdict) => ({ ...item, id, kind: 'benchmark', evidence, verdict, related: [item.id] })
  const local = report('local-case', 'local', 'fail')
  const production = report('production-case', 'production', 'pass')
  const external = report('vendor-case', 'official', 'pass')
  const mixed = makeIndex({ ...book, items: [{ ...item, related: [] }, production, external, local] })
  assert.deepEqual(compareTests(mixed.byId.get(item.id)), [local, production])
  assert.deepEqual(compareTests(mixed.byId.get(local.id)), [local])
  assert.deepEqual(compareTests(mixed.byId.get(external.id)), [])
  for (const row of index.rows) {
    for (const test of compareTests(row)) {
      const scope = scopeSection(test)
      assert.ok(scope?.body.en && scope.body.zh, test.id)
      assert.ok(['local', 'production'].includes(test.evidence))
    }
  }
  assert.equal(scopeSection({ sections: [] }), undefined)
})
