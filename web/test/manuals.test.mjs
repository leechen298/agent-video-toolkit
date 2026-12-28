import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { readFileSync, realpathSync } from 'node:fs'
import path from 'node:path'
import { test } from 'node:test'
import { fileURLToPath } from 'node:url'
import { developerTopics, manualForItem, manualHref, manuals, groups, startTopics } from '../src/manuals.ts'

const root = fileURLToPath(new URL('../../', import.meta.url))
const locales = ['en', 'zh', 'ja']
const book = JSON.parse(execFileSync(process.env.PYTHON || 'python3', ['-B', 'avt', 'export'], {
  cwd: root, encoding: 'utf8', maxBuffer: 32 * 1024 * 1024,
}))

test('all three readers use distinct, existing sources and stable article anchors', () => {
  const ids = new Set()
  const paths = new Set()
  assert.ok(manuals.length >= 19)
  for (const { title, source, group, id } of manuals) {
    assert.match(id, /^[a-z][a-z0-9-]*$/)
    assert.ok(!ids.has(id))
    ids.add(id)
    for (const values of [title, source, groups[group]]) {
      assert.deepEqual(Object.keys(values), locales)
      assert.ok(Object.values(values).every(text => text.trim().length > 0))
    }
    for (const lang of locales) {
      const file = path.join(root, source[lang])
      assert.ok(file.startsWith(root) && !paths.has(file), file)
      assert.equal(realpathSync(file), file)
      assert.match(readFileSync(file, 'utf8'), /^# \S/m)
      paths.add(file)
      const link = manualHref(lang, id)
      assert.equal(link, './manuals/' + lang + '.html#' + id)
    }
  }
  assert.equal(manualHref('en'), './manuals/en.html#production')
  for (const input of [['en', 'elsewhere'], ['en', '../'], ['fr'], ['__proto__']]) {
    assert.throws(() => manualHref(...input))
  }
})

test('match every helper in the export and jump to planning or setup when relevant', () => {
  const tools = book.items.filter(i => i.kind === 'tool')
  assert.deepEqual(new Set(tools.map(i => i.id)), new Set(manuals.filter(m => m.group === 'tools').map(m => m.id)))
  assert.ok(book.items.some(i => i.kind === 'recipe' && i.id === 'project-starter'))
  assert.ok(book.items.some(i => i.kind === 'recipe' && i.id === 'series-project'))
  assert.ok(book.items.some(i => i.kind === 'benchmark' && i.id === 'series-recovery'))
  assert.ok(book.items.some(i => i.kind === 'guide'))
  for (const item of book.items) {
    if (item.kind === 'tool') assert.equal(manualForItem(item), item.id)
    if (item.kind === 'guide') assert.equal(manualForItem(item), 'production')
    if (item.id === 'project-starter') assert.equal(manualForItem(item), 'project-starter')
    if (item.id === 'series-project') assert.equal(manualForItem(item), 'series-project')
    if (item.id === 'series-recovery') assert.equal(manualForItem(item), 'series-format')
    if (item.id === 'multilingual-mp4') assert.equal(manualForItem(item), 'media-packager')
    if (item.id === 'gltf-intake') assert.equal(manualForItem(item), 'gltf-inspector')
    if (item.id === 'denoise-motion-check') assert.equal(manualForItem(item), 'exr-check')
    if (item.id === 'city-base') assert.equal(manualForItem(item), undefined)
    if (item.kind === 'catalog') assert.equal(manualForItem(item), undefined)
  }
  assert.equal(manualForItem({kind: 'tool', id: '../../bad'}), undefined)
})

test('all reviewed articles have an in-app home and the developer footer stays focused', () => {
  const developer = developerTopics.map(m => m.id)
  assert.deepEqual(developer, ['agents', 'cli', 'contribute', 'architecture', 'adapters', 'languages', 'implementation', 'web'])
  const steps = new Set(Object.values(startTopics).flat())
  assert.deepEqual(steps, new Set(['first-animation', 'project-starter', 'series-project', 'series-format']))
  const details = book.items.map(manualForItem).filter(Boolean)
  assert.ok(developer.every(id => !details.includes(id) && !steps.has(id)))
  assert.deepEqual(new Set([...steps, ...details, ...developer]), new Set(manuals.map(m => m.id)))
})
