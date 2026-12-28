import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import { demoBase, drivePrompt, homeFilms, homeHref, pageRoute, paperPlanePrompt, showHighland } from '../src/firstFilm.ts'
import { hashFor, initial } from '../src/library.ts'
import { startHref, steps } from '../src/start.ts'

const read = name => readFileSync(new URL('../../' + name, import.meta.url))
const languages = ['en', 'zh', 'ja']
const files = ['highland.py', 'highland.mp4']
const hashes = Object.fromEntries(files.map(name => [
  name, createHash('sha256').update(read('web/examples/' + name)).digest('hex'),
]))

test('the root, brand and legacy start links share one localized home, separate from the guide', () => {
  for (const lang of languages) {
    const home = pageRoute('', lang)
    assert.equal(home.lang, lang)
    assert.equal(home.home, true)
    assert.equal(home.start, undefined)
    assert.deepEqual(pageRoute(homeHref(lang)), home)
    assert.deepEqual(pageRoute(startHref(lang), 'ja'), home)
    for (const step of steps) {
      const guide = pageRoute(startHref(lang, step))
      assert.equal(guide.lang, lang)
      assert.equal(guide.start, step)
      assert.equal(guide.home, false)
    }
    const browse = { ...initial, lang, q: 'water', category: 'vfx', page: 2, view: 'list' }
    for (const detail of ['', 'asset-ledger']) {
      const route = { ...browse, detail }
      assert.deepEqual(pageRoute(hashFor(route)), { ...route, home: false, start: undefined })
    }
  }
})

test('the homepage previews use local posters for both short films', () => {
  assert.deepEqual(homeFilms.map(film => [film.name, film.format, film.seconds]), [
    ['car', '3D', 4], ['plane', '2D', 5],
  ])
  const [car, plane] = homeFilms.map(film => read('web/examples/' + film.file))
  assert.equal(car.readUInt16BE(0), 0xffd8)
  assert.equal(plane.toString('ascii', 0, 4), 'RIFF')
  assert.equal(plane.toString('ascii', 8, 12), 'WEBP')
  const player = read('web/examples/paper-plane.html').toString()
  for (const lang of languages) assert.ok(player.includes(homeFilms[1].title[lang]))
})

test('the paper plane prompt works in an empty folder without the camper or project template', () => {
  const scenes = {
    en: ['5-second', 'original instrumental', 'piano and strings', 'press Play', 'sync', 'pause', 'seek', 'orange paper plane', 'kitten', 'offline', 'replay'],
    zh: ['5 秒', '无歌词的原创配乐', '钢琴和弦乐', '点击播放', '暂停', '拖动进度', '音画同步', '橙色纸飞机', '小猫', '离线', '重播'],
    ja: ['5 秒', '歌詞のないオリジナル曲', 'ピアノと弦楽器', '再生ボタン', '一時停止', '再生位置の変更', '同期', 'オレンジ色の紙飛行機', '子猫', 'オフライン', 'リプレイ'],
  }
  for (const lang of languages) {
    const prompt = paperPlanePrompt(lang)
    for (const term of [...scenes[lang], '2D', 'Canvas', 'paper-plane.html']) {
      assert.ok(prompt.includes(term), lang + ' is missing ' + term)
    }
    assert.doesNotMatch(prompt, /silent|无声|無音|highland|MyDrive|Blender|FFmpeg|AGENTS\.md|https?:|file:\/\/|\/Users\//i)
  }
})

test('in the library, the Highland example appears only in unfiltered recipes', () => {
  for (const lang of languages) {
    const recipes = pageRoute('#/browse?kind=recipe&lang=' + lang)
    assert.equal(showHighland(recipes), true)
    for (const change of [{ kind: '' }, { kind: 'tool' }, { q: 'ocean' }, { category: 'audio' },
      { type: 'workflow' }, { cost: 'free' }, { platform: 'Linux' }, { evidence: 'local' }, { verdict: 'pass' }]) {
      assert.equal(showHighland({ ...recipes, ...change }), false)
    }
  }
})

test('the three READMEs lead to creation, the library and both homepage films', () => {
  for (const [lang, suffix] of [['en', ''], ['zh', '.zh-CN'], ['ja', '.ja']]) {
    const text = read('README' + suffix + '.md').toString()
    const intro = text.split('<details>')[0]
    const home = new URL('../', demoBase).href
    for (const term of [home + '?lang=' + lang, home + '#/browse?lang=' + lang, ...homeFilms.map(film => film.title[lang])]) {
      assert.ok(intro.includes(term), lang + ' is missing ' + term)
    }
    for (const term of [home + '#/browse?kind=recipe&lang=' + lang,
      'web/examples/highland.jpg', 'Blender', 'FFmpeg', 'MyDrive/highland.mp4', 'MyDrive/highland.blend']) {
      assert.ok(text.includes(term), lang + ' is missing ' + term)
    }
  }
})

test('each localized copy action uses the default red camper, fixed inputs and the checked source bytes', () => {
  const script = read('web/examples/highland.py').toString()
  const movie = read('web/examples/highland.mp4')
  assert.ok(movie.length > 0 && movie.length <= 512 * 1024)
  assert.equal(movie.toString('ascii', 4, 8), 'ftyp')
  assert.match(script, /mkdir\(exist_ok=False\)/)
  assert.doesNotMatch(script, /https?:|file:|\/Users\/|shell=True/)
  assert.match(script, /add_argument\("--color", choices=COLORS, default="red"\)/)
  assert.ok(script.includes('"red": "EC3722"'))
  const soundtrack = {
    en: ['full original soundtrack', 'English voice', 'road sounds', 'plucked strings'],
    zh: ['完整保留', '英文配音', '行车声', '拨弦配乐'],
    ja: ['英語の声', '走行音', '弦を軽やかに弾く音楽', '音声トラックをそのまま'],
  }
  const local = {
    en: ['ask me for the location', 'Once I provide it', 'copy only the missing files', 'Stay offline', 'never overwrite'],
    zh: ['问我本机工具库的位置', '等我提供位置后', '只从', '缺少的文件', '不联网', '不覆盖'],
    ja: ['場所を私に尋ねて', '私が場所を伝えてから', '不足分だけ', 'ネットに接続せず', '上書きしない'],
  }
  for (const lang of languages) {
    for (const offline of [false, true]) {
      const prompt = drivePrompt(lang, hashes, offline)
      for (const term of soundtrack[lang]) assert.ok(prompt.includes(term), term)
      assert.ok(prompt.includes({ en: 'red camper', zh: '红色小车', ja: '赤い車' }[lang]))
      assert.ok(prompt.split('\n').includes('blender -b --factory-startup --python-exit-code 1 -P highland.py -- --out MyDrive'))
      assert.doesNotMatch(prompt, /--color/)
      if (offline) {
        assert.doesNotMatch(prompt, /https?:|file:|\/(?:Users|home)\/|[A-Z]:\\/i)
        for (const term of ['docs/examples/', ...local[lang]]) assert.ok(prompt.includes(term), term)
      } else {
        assert.ok(!prompt.includes('docs/examples/'))
      }
      for (const file of files) {
        assert.ok(prompt.includes((offline ? '' : demoBase) + file + '  SHA-256 ' + hashes[file]))
      }
    }
  }
})
