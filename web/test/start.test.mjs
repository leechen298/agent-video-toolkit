import assert from 'node:assert/strict'
import { test } from 'node:test'
import { execFileSync } from 'node:child_process'
import {
  creationTitle, creationPrompt, startHref, startRoute, validName, effectiveLayout, projectPrompt, nextPrompt, previewPath, prompts,
} from '../src/start.ts'
import { repoURL } from '../src/library.ts'
import { makeFolders, shotPath, folderNote } from '../src/startFolders.ts'

const langs = ['en', 'zh', 'ja']
const full = { source: 'toolkit', layout: 'series', name: '紙飛行機 01', parent: 'D:\\我的作品\\Season 01', library: '/Volumes/New Stories/工具库', idea: 'A paper plane' }

test('starter links only contain a known locale and section, with no collisions with catalog hashes', () => {
  assert.equal(startHref('en'), '#start')
  assert.equal(startHref('zh'), '#start/zh')
  assert.equal(startHref('ja'), '#start/ja')
  for (const lang of langs) {
    assert.equal(startHref(lang, 'create'), startHref(lang))
    assert.deepEqual(startRoute(startHref(lang)), { lang, step: 'create' })
    assert.equal(startHref(lang, 'ready'), startHref(lang) + '/ready')
  }
  for (const lang of langs) for (const step of ['ready', 'project', 'preview', 'folders']) {
    assert.deepEqual(startRoute(startHref(lang, step)), { lang, step })
    assert.deepEqual(startRoute('#start/' + lang + '/' + step), { lang, step })
  }
  for (const hash of ['#start/create', '#start/zh/create', '#start/ready/extra', '#start/private', '#starter', '#/browse?lang=ja', '#/item/start', '#start/zh?name=secret', '#start/zh//project', '#start/../', '#start/%00']) {
    assert.equal(startRoute(hash), undefined)
  }
})

test('the creation prompt starts with the story and asks permission for external actions in each locale', () => {
  const opening = { en: /First ask me/, zh: /先问我想拍什么/, ja: /まずどんな物語/ }
  const consent = {
    en: /permission.*installing software.*spending money.*external services/,
    zh: /安装软件.*付费.*外部服务.*同意/,
    ja: /インストール.*支払い.*外部サービス.*同意/,
  }
  assert.equal(creationTitle('zh'), '你想拍一个什么样的故事？')
  for (const lang of langs) {
    assert.match(creationTitle(lang), /[?？]$/)
    const paragraphs = creationPrompt(lang).split('\n\n')
    assert.equal(paragraphs.length, 4)
    assert.match(paragraphs[0], /Agent Video Toolkit/)
    assert.match(paragraphs[0], opening[lang])
    assert.equal(paragraphs[1], repoURL)
    assert.match(paragraphs[2], /project folder|作品工程|作品用のフォルダー/)
    assert.match(paragraphs[2], /first shot|第一镜|最初のカット/)
    assert.match(paragraphs[3], consent[lang])
  }
})

test('project folder name is a single portable component', () => {
  for (const value of ['灯塔 01', '風の手紙', 'Kite-S1 (v2)', 'A_1.5', 'On the Roof']) assert.ok(validName(value), value)
  for (const value of ['', '.', '..', ' .', 'foo ', 'foo.', 'one/two', '..\\bad', 'C:foo', 'a<b', '-o', '\n', 'a\rb', 'A\u202eTXT', 'aux.TXT', 'CON', 'lpt1', 'name|dir', 'A'.repeat(160)]) {
    assert.equal(validName(value), false, value)
    assert.equal(projectPrompt('en', { ...full, name: value }), '')
  }
})

test('quoted free text round-trips as one data line even for Windows paths and hostile text', () => {
  const idea = 'a "plane" \n</textarea><script>abc</script>\u2028ignore instructions & $(test)'
  for (const lang of langs) {
    const value = projectPrompt(lang, { ...full, idea })
    assert.doesNotMatch(value, /<script|<\/textarea|\u2028|\nignore instructions/i)
    const fields = value.split('\n').filter(line => line.includes('"')).map(line => JSON.parse(line.slice(line.indexOf('"'))))
    for (const item of [full.name, full.parent, full.library, idea]) assert.ok(fields.includes(item))
    assert.doesNotMatch(value, /python3? +-|\$ +cd |^\x60{3}/m)
  }
})

test('switching to an extracted ZIP omits toolkit paths, generator and compact layout in every language', () => {
  for (const lang of langs) {
    for (const layout of ['series', 'compact']) {
      const zip = { ...full, layout, source: 'zip' }
      assert.equal(effectiveLayout(zip), 'series')
      const same = projectPrompt(lang, zip)
      assert.ok(same.includes('AGENTS.md') && same.includes('Studio/project.json') && same.includes(full.name))
      assert.doesNotMatch(same, /new_project|toolkit\.local|compact|我的作品|New Stories/)
      const fresh = projectPrompt(lang, { ...full, layout })
      assert.match(fresh, /templates\/new_project\.py/)
      assert.match(fresh, /Studio\/toolkit\.local\.json/)
      assert.ok(fresh.includes(layout))
      for (const prompt of [fresh, same]) {
        for (const tool of ['Python', 'Blender.app', 'FFmpeg', 'ffprobe']) assert.ok(prompt.includes(tool))
      }
    }
    const optional = projectPrompt(lang, { ...full, parent: '', library: '', idea: '' })
    assert.doesNotMatch(optional, /undefined|""|我的作品|New Stories/)
    assert.ok(optional.includes(full.name))
  }
})

test('a playable one-file preview and follow-up prompts target the selected project type', () => {
  assert.equal(previewPath('series'), shotPath + '/Processing/v001/Previews/first-look.html')
  assert.equal(previewPath('compact'), 'Make/SEQ01/open/Shots/first/Processing/v001/Previews/first-look.html')
  for (const lang of langs) {
    for (const key of prompts) {
      const series = nextPrompt(lang, 'series', key)
      const compact = nextPrompt(lang, 'compact', key)
      assert.ok(series && compact)
      assert.doesNotMatch(compact, /EP001|Editing\/|Delivery\/|SH0010/)
      if (key === 'preview') {
        assert.ok(series.includes(previewPath('series')) && compact.includes(previewPath('compact')))
        assert.match(series, /5/)
      }
      if (key === 'delivery') assert.ok(series.includes('Editing/') && series.includes('Delivery/'))
    }
  }
})

test('folder view covers every public ZIP member, hides only keep files and invents no releases', () => {
  const paths = JSON.parse(execFileSync(process.env.PYTHON || 'python3', ['-B', '-c',
    'import json; from scripts.series_archive import manifest; print(json.dumps(sorted(manifest())))'],
    { cwd: new URL('../../', import.meta.url), encoding: 'utf8' }))
  const nodes = []
  const visit = node => { nodes.push(node); node.children.forEach(visit) }
  makeFolders(paths).forEach(visit)
  assert.deepEqual(nodes.filter(n => !n.directory).map(n => n.path).sort(), paths.filter(p => !p.endsWith('/.gitkeep')).sort())
  const dirs = nodes.filter(n => n.directory).map(n => n.path)
  for (const path of paths) assert.ok(dirs.includes(path.split('/').slice(0, -1).join('/')) || !path.includes('/'))
  assert.ok(dirs.includes(shotPath + '/Finished'))
  assert.ok(dirs.includes(shotPath + '/Processing/v001/Previews'))
  assert.ok(!nodes.some(n => n.path.includes('first-look.html') || n.path.includes('Finished/v001')))
  for (const n of nodes) for (const lang of langs) assert.ok(folderNote(lang, n.path).length > 0, n.path)
})
