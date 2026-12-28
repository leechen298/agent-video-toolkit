import assert from 'node:assert/strict'
import { test } from 'node:test'
import {
  counts, entryURL, filters, hashFor, initial, makeIndex, pageSize, pageSlice,
  readSaved, repoURL, routeFromHash, selectRows, suggestions,
} from '../src/library.ts'
import { typeLabel } from '../src/labels.ts'

const title = { zh: '浮雕', en: 'Emboss' }
const resource = {
  kind: 'catalog', id: 'emboss', type: 'plugin', title, summary: { zh: '字效', en: 'Title effects' },
  tags: ['Alpha', '文字'], categories: ['compositing'], evidence: 'research',
  related: ['official-report', 'grade-pass'], cost: 'free', platforms: ['Linux'],
  sections: [{ heading: title, body: { zh: '支持透明通道', en: 'Try the transparent channel.' } }],
  links: [],
}
function report(id, evidence, verdict, related) {
  return {
    ...resource, id, kind: 'benchmark', type: 'render-test', evidence, verdict, related,
    title: { zh: '字体测试', en: 'Font test' }, thumbnail: 'benchmarks/images/' + id + '.png',
  }
}
const book = {
  categories: [{ id: 'compositing', title: { zh: '合成与调色', en: 'Compositing' } }],
  items: [
    resource,
    report('grade-fail', 'local', 'fail', ['emboss', 'grade-pass']),
    report('grade-pass', 'production', 'pass', ['emboss']),
    report('official-report', 'official', 'conditional', ['emboss', 'grade-pass']),
    report('other-report', 'community', 'conditional', ['emboss']),
  ],
}
const index = makeIndex(book)
const ids = change => selectRows(index, { ...filters, ...change }).map(r => r.item.id)

test('round-trips multilingual searches, direct links, selected filters and view state', () => {
  const route = { ...initial, detail: 'grade-fail', kind: 'benchmark', lang: 'en', platform: 'Linux',
    category: 'compositing', type: 'render-test', verdict: 'fail', q: '透明 & alpha + #黑?', view: 'list', page: 4 }
  assert.deepEqual(routeFromHash(hashFor(route)), route)
  assert.equal(routeFromHash('#/item/emboss', 'en').detail, 'emboss')
  assert.equal(routeFromHash('#/item/emboss', 'en').lang, 'en')
  assert.deepEqual(routeFromHash('#/browse?kind=n/a&cost=abc&page=-1&verdict=other&view=bad'), initial)
})

test('legacy saved links return to browsing without restricting results', () => {
  const route = routeFromHash('#/browse?saved=1&lang=zh')
  assert.deepEqual(route, { ...initial, lang: 'zh' })
  assert.equal(hashFor(route), '#/browse?lang=zh')
  assert.deepEqual(ids(route), ids(filters))
})

test('matches all keywords across languages, full text and tags, with Unicode normalization', () => {
  assert.deepEqual(ids({ q: 'ＡＬＰＨＡ  通道 emboss', kind: 'catalog' }), ['emboss'])
  assert.deepEqual(ids({ q: 'emboss  missing' }), [])
  assert.deepEqual(ids({ q: '合成', kind: 'catalog', platform: 'Linux', cost: 'paid' }), [])
  assert.deepEqual(ids({ q: '合成', kind: 'catalog', platform: 'Linux', cost: 'free' }), ['emboss'])
  assert.deepEqual(ids({ q: '插件' }), ['emboss'])
  assert.deepEqual(suggestions(index, { ...filters, verdict: 'pass' }, ['missing', '渲染测试']), ['渲染测试'])
  assert.deepEqual(suggestions(index, { ...filters, cost: 'paid' }, ['渲染测试']), [])
  assert.equal(ids({ q: 'emboss' })[0], 'emboss')
  assert.equal(counts(index.rows).get('compositing'), 5)
})

test('reports are direct, measured and bidirectional, with no duplicates', () => {
  const row = index.byId.get('emboss')
  assert.equal(row.relations.length, 4)
  assert.deepEqual(row.reports.map(x => x.id).sort(), ['grade-fail', 'grade-pass'])
  assert.deepEqual(index.previews.map(x => x.id), ['grade-fail', 'grade-pass'])
  assert.deepEqual(ids({ kind: 'catalog', evidence: 'local' }), ['emboss'])
  assert.deepEqual(ids({ evidence: 'official' }), ['official-report'])
  assert.deepEqual(ids({ verdict: 'conditional' }), [])
})

test('verdict and evidence must come from one test, never a related comparison', () => {
  assert.deepEqual(ids({ evidence: 'local', verdict: 'pass' }), [])
  assert.deepEqual(ids({ kind: 'catalog', verdict: 'fail' }), ['emboss'])
  assert.deepEqual(ids({ kind: 'benchmark', verdict: 'fail' }), ['grade-fail'])
  assert.deepEqual(ids({ kind: 'benchmark', verdict: 'pass' }), ['grade-pass'])
  assert.deepEqual(ids({ evidence: 'production', kind: 'benchmark' }), ['grade-pass'])
})

test('comparison storage ignores malformed, unknown and duplicate IDs', () => {
  assert.equal(readSaved('[', index).size, 0)
  assert.equal(readSaved('{"id":"emboss"}', index).size, 0)
  const saved = readSaved('["gone","emboss",null,"emboss"]', index)
  assert.deepEqual([...saved], ['emboss'])
})

test('comparison storage restores the first four distinct valid entries in order', () => {
  const stored = ['gone', 'grade-pass', 'grade-pass', 'emboss', null, 'other-report', 'grade-fail', 'official-report']
  assert.deepEqual([...readSaved(JSON.stringify(stored), index)], ['grade-pass', 'emboss', 'other-report', 'grade-fail'])
})

test('pagination clamps to available pages', () => {
  assert.deepEqual(pageSlice([], 10), { page: 1, visible: [] })
  const rows = Array.from({ length: pageSize + 1 }, (_, i) => i)
  assert.deepEqual(pageSlice(rows, 99), { page: 2, visible: [pageSize] })
})

test('source code links work in the local checkout and on the published site', () => {
  const entry = 'tools/my tool/示例.py'
  const encoded = 'tools/my%20tool/' + encodeURIComponent('示例.py')
  assert.equal(entryURL(entry, true), '../' + encoded)
  assert.equal(entryURL(entry, false), repoURL + '/blob/main/' + encoded)
  for (const bad of [undefined, '', '../private', './src', '/root', '.env', 'tools/.git/info',
    'tools//src', 'tools/../src', 'tools/%2e%2E/src', 'C:/tools', '\\etc', 'file:x', 'https://x', 'a\nb']) {
    assert.equal(entryURL(bad, true), undefined)
    assert.equal(entryURL(bad, false), undefined)
  }
})

test('type labels distinguish import from interchange and gracefully handle new categories', () => {
  assert.notEqual(typeLabel('model-import', 'zh'), typeLabel('interchange', 'zh'))
  assert.equal(typeLabel('new-category', 'zh'), '其他类型')
  assert.equal(typeLabel('new-category', 'en'), 'New category')
})
