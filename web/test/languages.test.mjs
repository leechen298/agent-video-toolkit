import assert from 'node:assert/strict'
import { test } from 'node:test'
import {
  filters, hashFor, initial, makeIndex, readLanguage, reviewURL, routeFromHash, selectRows, visibleTags,
} from '../src/library.ts'
import { collection, findings, licenseLabel, linkLabel, platformLabel, pricing, proof, say, typeLabel } from '../src/labels.ts'

const languages = ['en', 'zh', 'ja']
test('show language-appropriate search aliases without changing the canonical list', () => {
  const tags = Object.freeze(['Review', '逐帧', '映像レビュー', 'メモ', 'JSON'])
  assert.deepEqual(visibleTags(tags, 'en'), ['Review', 'JSON'])
  assert.deepEqual(visibleTags(tags, 'zh'), ['Review', '逐帧', 'JSON'])
  assert.deepEqual(visibleTags(tags, 'ja'), ['Review', '映像レビュー', 'メモ', 'JSON'])
})
test('prefer explicit route, then query, then supported preference, then English', () => {
  assert.equal(readLanguage(null), 'en')
  assert.equal(readLanguage('__proto__'), 'en')
  assert.equal(readLanguage('ja'), 'ja')
  assert.equal(readLanguage('zh-CN'), 'zh')
  assert.equal(readLanguage('unsupported', 'zh'), 'zh')
  assert.equal(routeFromHash('#/browse?lang=unsupported', 'ja').lang, 'ja')
  assert.equal(routeFromHash('#/browse?lang=zh-CN', 'ja').lang, 'zh')
  for (const lang of languages) {
    const route = { ...initial, lang, detail: 'test', q: '映像 + 字幕', page: 3 }
    assert.deepEqual(routeFromHash(hashFor(route), 'zh'), route)
  }
})

test('localize only the allowlisted tool, in files and project subpaths', () => {
  const tool = {id: 'video-review', kind: 'tool', entry: 'tools/video-review/index.html'}
  for (const lang of languages) {
    assert.equal(reviewURL(tool, lang), './' + tool.entry + '?lang=' + lang)
    assert.equal(reviewURL({ ...tool, entry: 'tools/elsewhere' }, lang), undefined)
    assert.equal(reviewURL({ ...tool, id: 'different' }, lang), undefined)
    assert.equal(reviewURL({ ...tool, kind: 'catalog' }, lang), undefined)
  }
})

test('search Japanese, English and Chinese together and preserve original source data', () => {
  const title = {en: 'Matte', zh: '遮罩', ja: 'マット'}
  const subject = {
    id: 'matte', title, summary: {en: 'Shapes', zh: '形状'}, type: 'plugin', kind: 'catalog',
    categories: ['animation'], tags: ['VFX'], sections: [{heading: title, body: { ...title, ja: '透明な背景' }}],
    evidence: 'research', links: [], related: [],
  }
  const source = {version: 1, categories: [{id: 'animation', title}], items: [subject]}
  const before = JSON.stringify(source)
  const index = makeIndex(source)
  const hits = q => selectRows(index, { ...filters, q }, new Set())
  assert.equal(hits('ﾏｯﾄ 形状 matte 背景').length, 1)
  assert.equal(hits('プラグイン').length, 1)
  assert.equal(hits('ﾏｯﾄ unrelated').length, 0)
  assert.equal(index.rows[0].item.summary.ja, 'Shapes')
  assert.equal(JSON.stringify(source), before)
})

test('interface labels and rights guidance exist in all three languages', () => {
  for (const labels of [collection, findings, pricing, proof]) {
    for (const value of Object.values(labels)) assert.ok(languages.every(lang => value[lang]?.length))
  }
  assert.equal(say('ja')('Text', '文本', 'テキスト'), 'テキスト')
  assert.equal(linkLabel('Source', 'ja'), '配布元')
  assert.equal(platformLabel('Browser', 'ja'), 'ブラウザ')
  assert.equal(platformLabel('Linux', 'ja'), 'Linux')
  assert.match(licenseLabel('CC BY · Check source for version', 'ja'), /^CC BY · .*バージョン/)
  assert.equal(typeLabel('new-category', 'ja'), 'その他')
})
