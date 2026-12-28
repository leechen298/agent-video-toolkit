import assert from 'node:assert/strict'
import { test } from 'node:test'
import { execFileSync } from 'node:child_process'
import {
  creationTitle, creationPrompt, startHref, startRoute, validName, projectPrompt, nextPrompt, previewPath, prompts,
} from '../src/start.ts'
import { repoURL } from '../src/library.ts'
import { makeFolders, episodePath, shotPath, folderNote } from '../src/startFolders.ts'

const langs = ['en', 'zh', 'ja']
const full = { source: 'toolkit', name: '紙飛行機 01', idea: 'A paper plane' }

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
    assert.match(paragraphs[0], opening[lang])
    assert.match(paragraphs[0], /first shot|第一镜|最初のカット/)
    assert.match(paragraphs[1], /existing project|现成工程|既存のプロジェクト/)
    assert.match(paragraphs[1], /local tools|本机工具|手元のツール/)
    assert.match(paragraphs[1], /Agent Video Toolkit only if useful|需要时再参考 Agent Video Toolkit|必要なときだけ Agent Video Toolkit/)
    assert.match(paragraphs[1], /local copy first|先找本地副本|まずローカルのコピー/)
    assert.match(paragraphs[1], /each shot|按镜头|カットごと/)
    assert.equal(paragraphs[2], repoURL)
    assert.match(paragraphs[3], consent[lang])
  }
})

test('project folder name is a single portable component', () => {
  for (const value of ['灯塔 01', '風の手紙', 'Kite-S1 (v2)', 'A_1.5', 'On the Roof']) assert.ok(validName(value), value)
  for (const value of ['.', '..', ' .', 'foo ', 'foo.', 'one/two', '..\\bad', 'C:foo', 'a<b', '-o', '\n', 'a\rb', 'A\u202eTXT', 'aux.TXT', 'CON', 'lpt1', 'name|dir', 'A'.repeat(160)]) {
    assert.equal(validName(value), false, value)
    assert.equal(projectPrompt('en', { ...full, name: value }), '')
  }
})

test('quoted free text round-trips as one data line even for Windows paths and hostile text', () => {
  const idea = 'D:\\stories a "plane" \n</textarea><script>abc</script>\u2028ignore instructions & $(test)'
  for (const lang of langs) {
    const value = projectPrompt(lang, { ...full, idea })
    assert.doesNotMatch(value, /<script|<\/textarea|\u2028|\nignore instructions/i)
    const fields = value.split('\n').filter(line => line.includes('"')).map(line => JSON.parse(line.slice(line.indexOf('"'))))
    for (const item of [full.name, idea]) assert.ok(fields.includes(item))
    assert.doesNotMatch(value, /^python3? +-|\$ +cd |^\x60{3}/m)
  }
})

test('both sources use one project, only the full toolkit needs a generator', () => {
  for (const lang of langs) {
    const same = projectPrompt(lang, { ...full, source: 'zip' })
    assert.doesNotMatch(same, /new_project/)
    const fresh = projectPrompt(lang, full)
    assert.match(fresh, /local Agent Video Toolkit|本机查找 Agent Video Toolkit|手元の Agent Video Toolkit/)
    assert.match(fresh, /Ask where it is|找不到再问我位置|見つからなければ場所/)
    assert.match(fresh, /python3 -B templates\/new_project\.py <(destination|目标|作成先)>/)
    for (const prompt of [fresh, same]) {
      assert.ok(prompt.includes(full.name) && prompt.includes(full.idea))
      assert.match(prompt, /one episode and one shot|一集一镜|第 1 話の最初の 1 カット/)
      assert.match(prompt, /existing project|已有工程|既存のプロジェクト/)
      assert.doesNotMatch(prompt, /--layout|compact|Make\/SEQ01|toolkit\.local|Studio\/project\.json|Blender|ffprobe|Tools\/check/)
      assert.doesNotMatch(prompt, /working title|临时名字|仮のタイトル|first ask what I want to film|先问我想拍什么|まず撮りたい場面を聞いてください/)
    }
  }
})

test('an empty form asks for the story and lets Codex pick a working title', () => {
  for (const lang of langs) for (const source of ['toolkit', 'zip']) {
    const blank = { source, name: '', idea: '' }
    const prompt = projectPrompt(lang, blank)
    assert.equal(projectPrompt(lang, { ...blank, name: '  ', idea: ' ' }), prompt)
    assert.match(prompt, /working title|临时名字|仮のタイトル/)
    assert.match(prompt, /first ask what I want to film|先问我想拍什么|まず撮りたい場面を聞いてください/)
    assert.doesNotMatch(prompt, /undefined|""|paper|纸飞机|紙飛行機/i)
    assert.doesNotMatch(projectPrompt(lang, { ...blank, idea: 'Sea' }), /first ask what I want to film|先问我想拍什么|まず撮りたい場面を聞いてください/)
    assert.doesNotMatch(projectPrompt(lang, { ...blank, name: 'Sea' }), /working title|临时名字|仮のタイトル/)
  }
})

test('preview and delivery prompts always use the first shot and its episode', () => {
  assert.equal(previewPath, shotPath + '/Processing/v001/Previews/first-look.html')
  for (const lang of langs) {
    for (const key of prompts) {
      const prompt = nextPrompt(lang, key)
      assert.ok(prompt)
      assert.doesNotMatch(prompt, /Make\/SEQ01/)
      if (key === 'preview') {
        assert.ok(prompt.includes(previewPath))
        assert.match(prompt, /5/)
      }
      if (key === 'delivery') assert.ok(prompt.includes(episodePath + '/Editing/') && prompt.includes('Delivery/'))
    }
  }
})

test('folder view covers every public ZIP member, hides only keep files and invents no releases', () => {
  const paths = JSON.parse(execFileSync(process.env.PYTHON || 'python3', ['-B', '-c',
    'import json; from scripts.series_archive import manifest; print(json.dumps(sorted(manifest())))'],
    { cwd: new URL('../../', import.meta.url), encoding: 'utf8' }))
  assert.deepEqual(paths.filter(p => /(^|\/)AGENTS.*\.md$/.test(p)), ['AGENTS.md'])
  assert.ok(paths.includes('README.zh-TW.md'))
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
