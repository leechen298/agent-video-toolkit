import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import { test } from 'node:test'
import { fileURLToPath } from 'node:url'
import { repoURL } from '../src/library.ts'
import { manuals } from '../src/manuals.ts'
import { renderManual } from '../scripts/markdown.mjs'

const repo = fileURLToPath(new URL('../../', import.meta.url))
const cli = manuals.find(m => m.id === 'cli')
const locales = ['en', 'zh', 'ja']
const read = (id, lang) => renderManual(repo, manuals.find(m => m.id === id), lang, manuals)

// Substitute just the bytes of one reviewed source. No temp checkout, repo
// writes, network, browser, generated site or long-running process required.
function sample(t, body, lang = 'en') {
  const original = fs.readFileSync
  const mock = t.mock.method(fs, 'readFileSync', (file, ...args) =>
    file === path.join(repo, cli.source[lang]) ? Buffer.from(body) : original(file, ...args))
  try {
    return renderManual(repo, cli, lang, manuals)
  } finally {
    mock.mock.restore()
  }
}

test('each source renders deterministically without a second title or language bar', () => {
  assert.ok(manuals.length >= 19)
  for (const item of manuals) {
    const translations = new Set()
    for (const lang of locales) {
      const html = read(item.id, lang)
      const label = item.source[lang]
      assert.equal(read(item.id, lang), html, label)
      assert.ok(html.length > 100, label)
      assert.doesNotMatch(html, /<\/?(?:h1|html|script|img|iframe|link|style|object|svg|form)\b/i, label)
      assert.doesNotMatch(html, /<[^>]+\son\w+=/i, label)
      assert.doesNotMatch(html.replace(/<[^>]*>/g, ''), /English\s*·\s*简体中文\s*·\s*(?:繁體中文\s*·\s*)?日本語/, label)
      assert.ok(!html.includes(repo), label)
      for (const [tag, href] of html.matchAll(/<a href="([^"]+)"[^>]*>/g)) {
        if (href.startsWith('https://')) {
          assert.match(tag, /target="_blank" rel="noopener noreferrer"/)
        } else if (href.includes('#')) {
          const [, to] = /^(?:\.\/(?:en|zh|ja)\.html)?#([a-z0-9-]+)$/.exec(href) ?? []
          assert.ok(manuals.some(m => m.id === to), href)
        } else {
          assert.match(href, /^\.\.\/(?:(?:index|tools\/video-review\/index)\.html\?lang=(?:en|zh|ja)|licenses\.txt)$/)
        }
      }
      translations.add(html)
    }
    assert.equal(translations.size, 3, item.id)
  }
})

test('real review links, code, tables and menus before or after headings', () => {
  for (const lang of locales) {
    assert.ok(read('video-review', lang).includes(`href="../tools/video-review/index.html?lang=${lang}"`))
    assert.ok(read('web', lang).includes(`href="../index.html?lang=${lang}"`))
    assert.match(read('adapters', lang), /href="#render-queue"/)
    const contract = read('architecture', lang)
    assert.match(contract, /<table>/)
    assert.match(contract, /<pre><code class="language-json">/)
    assert.match(contract, /<pre><code>pre-production generative-ai/)
    assert.match(read('gltf-inspector', lang), /<pre><code[^>]*>[^<]*\n# Only for an eligible compressed asset/)
  }
})

test('the four-language template menu stays local without adding a website locale', t => {
  const menu = 'English · [简体中文](cli.zh-CN.md) · [繁體中文](../templates/video-project/README.zh-TW.md) · [日本語](cli.ja.md)'
  for (const intro of [menu + '\n\n# Title', '# Title\n\n' + menu]) {
    assert.equal(sample(t, intro + '\n\nBody').trim(), '<p>Body</p>')
  }
  assert.deepEqual(Object.keys(manuals.find(m => m.id === 'series-project').source), locales)
})

test('a shell comment, literal tags, tables and unrelated links survive rendering', t => {
  const snippet = [
    '# Source title', '', 'English · [简体中文](cli.zh-CN.md) · [日本語](cli.ja.md)',
    '', '## Create', '', '~~~sh', '# Keep this line', 'echo "<ok> &" > result', '~~~',
    '', '| ID | Criterion |', '|---|---|', '| 0 | **keep** |',
    '', '<script>never()</script>', '', '<img src="broken" onerror="never()">',
    '', '[Ordinary link](../LICENSE)',
  ].join('\n')
  const html = sample(t, snippet)
  assert.match(html, /^<h2>Create<\/h2>/)
  assert.match(html, /# Keep this line\necho &quot;&lt;ok&gt; &amp;&quot; &gt; result/)
  assert.match(html, /<td><strong>keep<\/strong><\/td>/)
  assert.match(html, /&lt;script&gt;never\(\)&lt;\/script&gt;/)
  assert.doesNotMatch(html, /<(?:img|script)\b/)
  assert.match(html, /href="\.\.\/licenses.txt">Ordinary link/)
  assert.match(sample(t, '# Source\n\nEnglish, 简体中文 and 日本語 are available.'), /available/)
})

test('reader links keep their topic and language, source files and folders go to GitHub', t => {
  const html = sample(t, [
    '# Example', '', '[Local](architecture.zh-CN.md)', '[Default](adapters.md)',
    '[Japanese](implementation.ja.md)', '[Main](../README.md)', '[Review](../tools/video-review/index.html)',
    '[Repo](../tools/)', '[Source](../scripts/check_languages.py#L5)',
    '[Link](https://example.org/a%20b?v=2&lang=en#details)',
  ].join('\n'), 'zh')
  for (const href of ['#architecture', '#adapters', './ja.html#implementation',
    '../index.html?lang=zh', '../tools/video-review/index.html?lang=zh',
    repoURL + '/tree/main/tools', repoURL + '/blob/main/scripts/check_languages.py#L5',
    'https://example.org/a%20b?v=2&amp;lang=en#details']) {
    assert.ok(html.includes(`href="${href}"`), href)
  }
  assert.equal(html.match(/target="_blank" rel="noopener noreferrer"/g).length, 3)
  assert.equal(html.match(/data-checkout=/g).length, 2)
  assert.ok(html.includes('data-checkout="scripts/check_languages.py#L5"'))
  assert.ok(html.includes('data-checkout="tools"'))
  const outside = sample(t, '# Title\n\n[Online](' + repoURL + '/blob/main/scripts/example.py)')
  assert.doesNotMatch(outside, /data-checkout/)
})

test('reject unsafe addresses, non-portable paths and remote media', t => {
  for (const bad of [
    '/absolute', '//example.org/file', '../../outside', '..%2F..%2Fescape', '%252e%252e/file',
    '../.git/config', '../output/notes.md', '../web/node_modules/markdown-it/package.json',
    'missing-file.md', 'C:/file', 'http://example.org', 'https://localhost',
    'https://127.0.0.1', 'https://a.internal', 'https://name@example.org',
    'https://example.org/a%0Ab', 'https://example.org/?signature=placeholder',
    'javascript:alert(0)', 'java&#x73;cript:alert(0)', 'data:text/html,abc', 'file:///example',
  ]) assert.throws(() => sample(t, '# Test\n\n[Open](' + bad + ')'), Error, bad)
  assert.throws(() => sample(t, '# Test\n\n![tracking](https://example.org/pixel.png)'), /Images/)
  assert.throws(() => sample(t, '# Test\n\n![inline](data:image/png;base64,AAAA)'), /Images/)
  assert.throws(() => sample(t, '# Test\n\n~~~sh\nread ~/example\n~~~'), /Private path/)
})

test('reject unregistered files, invalid headings and symlinks at any level', t => {
  const forged = { ...cli, source: { ...cli.source, en: 'README.md' } }
  assert.throws(() => renderManual(repo, forged, 'en', manuals), /Unregistered/)
  assert.throws(() => renderManual(repo, cli, 'xx', manuals), /Unregistered/)
  assert.throws(() => renderManual(repo, cli, 'en', [...manuals, cli]), /ID/)
  assert.throws(() => sample(t, '## No title'), /title/)
  assert.throws(() => sample(t, '# First\n\n# Second'), /title/)
  const original = fs.lstatSync
  for (const link of ['guides', 'guides/cli.md', 'LICENSE']) {
    const mock = t.mock.method(fs, 'lstatSync', (file, ...args) =>
      file === path.join(repo, link)
        ? { isDirectory: () => false, isFile: () => false, isSymbolicLink: () => true }
        : original(file, ...args))
    try {
      assert.throws(() => sample(t, '# Test\n\n[License](../LICENSE)'), /indirect/)
    } finally {
      mock.mock.restore()
    }
  }
})
