import assert from 'node:assert/strict'
import { test } from 'node:test'
import { manualPage } from '../scripts/manual-page.mjs'
import { manuals, groups, manualForItem, manualHref } from '../src/manuals.ts'

const sample = manuals.map(m => ({ ...m, html: `<p>Text for ${m.id}</p><pre><code>&lt;ok&gt;</code></pre>` }))

test('renders semantic, offline articles and language links without client-side HTML', () => {
  for (const lang of ['en', 'zh', 'ja']) {
    const page = manualPage(lang, sample, groups)
    assert.ok(page.includes(`<html lang="${lang === 'zh' ? 'zh-CN' : lang}">`))
    assert.ok(page.includes(`href="../index.html?lang=${lang}"`))
    assert.match(page, /href="\.\/reader\.css"/)
    assert.match(page, /<script defer src="\.\/reader\.js"><\/script>/)
    assert.match(page, /href="\.\.\/assets\/mark\.svg"/)
    assert.doesNotMatch(page, /https?:|type="module"|\son[a-z]+=/)
    assert.deepEqual([...page.matchAll(/<article id="([^"]+)">/g)].map(m => m[1]), manuals.map(m => m.id))
    for (const m of sample) {
      assert.ok(page.includes(`href="#${m.id}"`))
      assert.ok(page.includes(`<h1>${m.title[lang]}</h1>`))
      assert.ok(page.includes(m.html))
      for (const to of ['en', 'zh', 'ja'].filter(l => l !== lang)) {
        assert.ok(page.includes(`href="./${to}.html#${m.id}"`))
      }
    }
  }
})

test('escapes visible labels and rejects malformed or duplicated destinations', () => {
  const first = sample[0]
  const edited = { ...first, title: { ...first.title, en: 'Try <markup> & "quotes"' } }
  const page = manualPage('en', [edited], groups)
  assert.match(page, /Try &lt;markup&gt; &amp; &quot;quotes&quot;/)
  assert.doesNotMatch(page, /<markup>/)
  for (const changed of [{id: 'x" hidden'}, {id: 'topic--1'}, {id: 'reading'}, {id: 'copy-button'}, {group: 'missing'}, {html: ''}]) {
    assert.throws(() => manualPage('en', [{...first, ...changed}], groups))
  }
  assert.throws(() => manualPage('en', [first,first], groups))
  assert.throws(() => manualPage('en', [], groups))
  assert.throws(() => manualPage('fr', sample, groups))
})

test('links tools, guides and the starter to the registered article in each locale', () => {
  for (const lang of ['en','zh','ja']) {
    for (const manual of manuals.filter(m => m.group === 'tools')) {
      const id = manualForItem({ kind: 'tool', id: manual.id })
      assert.equal(id, manual.id)
      assert.equal(manualHref(lang,id), `./manuals/${lang}.html#${id}`)
    }
    assert.equal(manualHref(lang), `./manuals/${lang}.html#production`)
  }
  assert.equal(manualForItem({kind:'guide', id:'production-research'}), 'production')
  assert.equal(manualForItem({kind:'recipe', id:'project-starter'}), 'project-starter')
  assert.equal(manualForItem({kind:'catalog', id:'video-review'}), undefined)
  assert.throws(() => manualHref('ja', '../not-a-manual'))
})
