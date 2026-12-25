import assert from 'node:assert/strict'
import { test } from 'node:test'
import { manualPage } from '../scripts/manual-page.mjs'
import { manuals, groups } from '../src/manuals.ts'

const pages = manuals.map(m => ({ ...m, html: '<p>Guide body</p>' }))
const starter = pages.find(m => m.id === 'series-project')

for (const [lang, action, unpack, readme] of [
  ['en', 'Download', 'Unzip', 'README.md'],
  ['zh', '下载', '解压', 'README.zh-CN.md'],
  ['ja', 'ダウンロード', '展開', 'README.ja.md'],
]) {
  test(lang + ' offers one local ZIP between the series title and its guide without JavaScript', () => {
    const html = manualPage(lang, pages, groups)
    const count = needle => html.split(needle).length - 1
    assert.equal(count(' download='), 1)
    assert.equal(count('../downloads/series-project.zip'), 1)
    const article = html.match(/<article id="series-project">([\s\S]*?)<\/article>/)[1]
    const panel = article.match(/<\/h1>([\s\S]*?)<div class="prose">/)[1]
    const anchor = panel.match(/<a\s[^>]*>[\s\S]*?<\/a>/)[0]
    const href = anchor.match(/\shref="([^"]+)"/)[1]
    assert.equal(href, '../downloads/series-project.zip')
    assert.match(anchor, / download="series-project\.zip"/)
    assert.match(anchor, / aria-describedby="series-unpack"/)
    assert.equal(count(' id="series-unpack"'), 1)
    assert.doesNotMatch(panel, /<script| on\w+=|tabindex=|data-checkout| target=/)
    assert.ok(anchor.includes(action) && anchor.includes('ZIP'))
    assert.ok(panel.includes(unpack) && panel.includes(readme))
    for (const root of ['file:///offline/collection/', 'https://example.org/toolkit/']) {
      const base = root + 'manuals/' + lang + '.html#series-project'
      assert.equal(new URL(href, base).href, root + 'downloads/series-project.zip')
    }
  })
}

test('other articles never inherit the download, even with the same title', () => {
  const html = manualPage('en', [{ ...starter, id: 'another-page' }], groups)
  assert.doesNotMatch(html, / download=|series-project\.zip/)
})

test('unpack instructions cannot duplicate another chapter ID', () => {
  assert.throws(() => manualPage('en', [starter, { ...starter, id: 'series-unpack' }], groups))
})
