import assert from 'node:assert/strict'
import fs from 'node:fs'
import { fileURLToPath } from 'node:url'
import { test } from 'node:test'
import path from 'node:path'
import { starterPage, verifyStarterPage } from '../scripts/starter-page.mjs'
import { manuals } from '../src/manuals.ts'
import { startTitle } from '../src/start.ts'
import { shotPath } from '../src/startFolders.ts'

const repo = fileURLToPath(new URL('../../', import.meta.url))
const first = manuals.find(m => m.id === 'first-animation')
const read = name => fs.readFileSync(path.join(repo, name),'utf8')

test('the first-shot example works offline and stays out of blank projects', () => {
  const sample = read('web/examples/paper-plane.html')
  assert.ok(Buffer.byteLength(sample) <= 160 * 1024)
  assert.doesNotMatch(sample, /<script[^>]*\ssrc=|<(?:audio|video|iframe|embed|form|img|link)\b|https?:|file:\/\/|\/Users\/|\b(?:fetch|localStorage|sessionStorage|XMLHttpRequest|WebSocket)\b/i)
  assert.match(sample, /<html lang="en">/)
  assert.match(sample, /type="range"[^>]*max="5"/)
  for (const text of ['Play', 'Replay', '播放', '重播', '再生', 'リプレイ']) {
    assert.ok(sample.includes(text))
  }
  assert.ok(!starterPage(repo).includes('paper-plane.html'))
  assert.ok(!fs.existsSync(path.join(repo, 'templates/series-project/first-look.html')))
})

test('the paper plane score is a single inline MP3 with a valid frame header', () => {
  const sample = read('web/examples/paper-plane.html')
  assert.equal(sample.match(/data:audio\//gi)?.length, 1)
  const payload = /new Audio\('data:audio\/mpeg;base64,([a-zA-Z0-9+/]+={0,2})'\)/.exec(sample)?.[1]
  assert.ok(payload, 'Missing base64 MP3')
  const mp3 = Buffer.from(payload, 'base64')
  assert.equal(mp3.toString('base64'), payload)
  // A leading ID3v2 tag stores its payload size in four seven-bit bytes.
  let offset = 0
  if (mp3.toString('ascii', 0, 3) === 'ID3') {
    offset = 10 + mp3.subarray(6, 10).reduce((size, byte) => size * 128 + byte, 0)
  }
  assert.ok(mp3.length > offset + 4)
  assert.equal(mp3[offset], 0xff)
  assert.equal(mp3[offset + 1] & 0xe6, 0xe2) // MPEG sync and Layer III
  assert.notEqual(mp3[offset + 2] & 0x0c, 0x0c) // reserved sample rate
})

test('the self-contained guide matches all three reviewed sources and opens without JavaScript', () => {
  verifyStarterPage(repo)
  const html = starterPage(repo)
  assert.equal(html,read('templates/series-project/START-HERE.html'))
  assert.doesNotMatch(html,/<(?:script|link|iframe|form|input|video|img|object|embed)\b|@import|url\(|file:\/\/|\/Users\//i)
  assert.equal((html.match(/<article id=/g) || []).length, 3)
  for (const l of ['en','zh','ja']) {
    assert.ok(html.includes('href="#'+l+'"'))
    assert.ok(html.includes('<article id="'+l+'"'))
    assert.ok(html.includes(first.title[l]))
  }
  for (const [,url] of html.matchAll(/ href="([^"]+)"/g)) {
    assert.match(url,/^(?:https:\/\/|#(?:zh|en|ja)$|\.\/(?:README|FORMAT)(?:\.zh-CN|\.ja)?\.md$)/)
  }
})

test('a reader can reach the correct preview from the README, wizard or ZIP', () => {
  const links = new Set()
  const clip = shotPath+'/Processing/v001/Previews/first-look.html'
  for (const [l,suffix] of [['en',''],['zh','.zh-CN'],['ja','.ja']]) {
    const intro = read('README'+suffix+'.md')
    const guide = read(first.source[l])
    assert.ok(intro.includes(first.source[l]))
    assert.ok(intro.includes('docs/downloads/series-project.zip'))
    for (const text of [intro,guide]) {
      assert.ok(text.includes(startTitle(l)))
      assert.ok(text.includes(clip))
      assert.ok(text.includes('START-HERE.html'))
      assert.ok(text.includes('docs/index.html'))
      assert.ok(text.includes('Delivery/'))
    }
    assert.ok((guide.match(/^> /gm)||[]).length>=8)
    assert.ok(guide.includes('ffprobe') && guide.includes('Python 3.11') && guide.includes('Blender.app'))
    const urls = [...guide.matchAll(/\]\((https:\/\/[^)]+)\)/g)].map(m=>m[1]).sort()
    assert.ok(urls.includes('https://ffmpeg.org/download.html'))
    assert.ok(urls.includes('https://learn.chatgpt.com/docs/app'))
    links.add(JSON.stringify(urls))
  }
  assert.equal(links.size,1)
})
