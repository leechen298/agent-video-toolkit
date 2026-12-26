import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import { demoBase, drivePrompt, homeHref, isHome, paint } from '../src/firstFilm.ts'
import { hashFor, initial, routeFromHash } from '../src/library.ts'
import { startHref } from '../src/start.ts'

const read = name => readFileSync(new URL('../../' + name, import.meta.url))
const languages = ['en', 'zh', 'ja']
const files = ['highland.py', 'highland.mp4']
const hashes = Object.fromEntries(files.map(name => [
  name, createHash('sha256').update(read('web/examples/' + name)).digest('hex'),
]))

test('a new visitor sees the film, existing links still open their tools and guides', () => {
  assert.ok(isHome(''))
  for (const lang of languages) {
    assert.ok(isHome(homeHref(lang)))
    assert.equal(routeFromHash(homeHref(lang)).lang, lang)
    for (const hash of [hashFor({ ...initial, lang }), '#/item/asset-ledger?lang=' + lang,
      startHref(lang), startHref(lang, 'project')]) assert.equal(isHome(hash), false)
  }
})

test('the three READMEs lead to the same example and an independently accessible library', () => {
  for (const [lang, suffix] of [['en', ''], ['zh', '.zh-CN'], ['ja', '.ja']]) {
    const text = read('README' + suffix + '.md').toString().split('<details>')[0]
    const home = new URL('../', demoBase).href
    for (const term of [home + '?lang=' + lang, home + '#/browse?lang=' + lang,
      'web/examples/highland.jpg', 'Blender', 'FFmpeg', 'MyDrive/highland.mp4', 'MyDrive/highland.blend']) {
      assert.ok(text.includes(term), lang + ' is missing ' + term)
    }
  }
})

test('each localized copy action uses the chosen color, fixed inputs and the checked source bytes', () => {
  const script = read('web/examples/highland.py').toString()
  const movie = read('web/examples/highland.mp4')
  assert.ok(movie.length > 0 && movie.length <= 512 * 1024)
  assert.equal(movie.toString('ascii', 4, 8), 'ftyp')
  assert.match(script, /mkdir\(exist_ok=False\)/)
  assert.doesNotMatch(script, /https?:|file:|\/Users\/|shell=True/)
  for (const lang of languages) {
    for (const [tone, name] of Object.entries(paint)) {
      assert.ok(script.includes('"' + tone + '": "' + name.hex.slice(1).toUpperCase() + '"'))
      for (const offline of [false, true]) {
        const prompt = drivePrompt(lang, tone, hashes, offline)
        assert.ok(prompt.toLowerCase().includes(name[lang].toLowerCase()))
        assert.ok(prompt.includes('blender -b --factory-startup --python-exit-code 1 -P highland.py -- --out MyDrive --color ' + tone))
        if (offline) assert.doesNotMatch(prompt, /https?:|file:\/\//)
        for (const file of files) {
          assert.ok(prompt.includes((offline ? '' : demoBase) + file + '  SHA-256 ' + hashes[file]))
        }
      }
    }
  }
})
