// Build entirely from the checked local library. The public folder has no server dependency.
import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync, existsSync, readdirSync, realpathSync, mkdirSync, renameSync, rmSync, mkdtempSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { build } from 'esbuild'
import { bundledTool, entryURL, reviewPage } from '../src/library.ts'
import { manuals, groups } from '../src/manuals.ts'
import { renderManual } from './markdown.mjs'
import { verifyStarterPage } from './starter-page.mjs'
import { manualPage } from './manual-page.mjs'

const web = fileURLToPath(new URL('../', import.meta.url))
const repo = path.resolve(web, '..')
const out = path.join(repo, 'docs')
const read = file => readFileSync(file, 'utf8')
// Confirm that the source and both translations have been reviewed together.
// Never acknowledge a review or replace an existing build on failure.
execFileSync(process.env.PYTHON || 'python3', ['-B', 'scripts/check_languages.py'], {
  cwd: repo, stdio: ['ignore', 'ignore', 'inherit'],
})
const book = JSON.parse(execFileSync(process.env.PYTHON || 'python3', ['-B', 'avt', 'export'], {
  cwd: repo, encoding: 'utf8', maxBuffer: 32 * 1024 * 1024,
}))
if (book.version !== 1 || !Array.isArray(book.items) || !book.items.length || !Array.isArray(book.categories)) {
  throw Error('Expected a non-empty Agent Video Toolkit v1 export.')
}
for (const { entry } of book.items) {
  if (entry && (!entryURL(entry, true) || realpathSync(path.join(repo, entry)) !== path.join(repo, entry))) {
    throw Error('Invalid source entry in export.')
  }
}

// Include the exact archive inventory. Never scan the project folders at runtime.
const reviewed = read(path.join(repo, 'schemas/languages.lock.json'))
const { documents } = JSON.parse(reviewed)
const projectFile = 'downloads/video-project.zip'
const archive = execFileSync(process.env.PYTHON || 'python3',
  ['-B', 'scripts/series_archive.py', '--stdout'], { cwd: repo, maxBuffer: 256 * 1024 })
if (createHash('sha256').update(archive).digest('hex') !== documents['docs/' + projectFile]) {
  throw Error('The starter changed after review. Verify the source before rebuilding.')
}
verifyStarterPage(repo)
const archivePaths = JSON.parse(execFileSync(process.env.PYTHON || 'python3', ['-I', '-B', '-c', `
from io import BytesIO
import json, sys
from zipfile import ZipFile
with ZipFile(BytesIO(sys.stdin.buffer.read())) as archive:
    names = archive.namelist()
    if archive.testzip() or not names or any(not n.startswith("video-project/") for n in names):
        raise ValueError("Expected a valid starter bundle")
    print(json.dumps([n.split("/", 1)[1] for n in names]))
`], { cwd: repo, input: archive, encoding: 'utf8' }))

// Only the camper recipe pins source and film hashes in its copyable prompt.
const intro = new Map()
const hashes = {}
for (const name of ['highland.py', 'highland.mp4', 'highland.jpg', 'paper-plane.webp', 'idea.webp', 'camera.webp', 'movie.webp']) {
  const file = 'examples/' + name
  const source = path.join(web, file)
  if (realpathSync(source) !== source) throw Error('Indirect example path: ' + file)
  const data = readFileSync(source)
  const digest = createHash('sha256').update(data).digest('hex')
  if (digest !== documents['web/' + file]) throw Error('Unreviewed example: ' + file)
  intro.set(file, data)
  if (name === 'highland.py' || name === 'highland.mp4') hashes[name] = digest
}

// Render each reviewed source once for both the in-context help and legacy URLs.
const pagesByLanguage = new Map()
const sections = new Map()
for (const lang of ['en', 'zh', 'ja']) {
  const pages = manuals.map(manual => {
    const source = manual.source[lang]
    if (!Object.hasOwn(documents, source)) throw Error('Unreviewed manual: ' + source)
    const html = renderManual(repo, manual, lang, manuals)
    // Section links are ordinal. A missing heading could redirect a translated link.
    const count = html.match(/<h2>/g)?.length ?? 0
    if (lang === 'en') sections.set(manual.id, count)
    if (count !== sections.get(manual.id)) throw Error('Mismatched section count: ' + source)
    return { ...manual, html }
  })
  pagesByLanguage.set(lang, pages)
}
const articles = Object.fromEntries([...pagesByLanguage].map(([lang, pages]) =>
  [lang, Object.fromEntries(pages.map(({ id, html }) => [id, html]))]))

const bundle = await build({
  absWorkingDir: web, entryPoints: ['src/main.tsx', 'src/style.css'],
  outdir: 'assets', entryNames: 'app', write: false, metafile: true,
  bundle: true, format: 'iife', platform: 'browser', target: 'es2021',
  minify: true, charset: 'utf8', legalComments: 'inline', define: {
    'process.env.NODE_ENV': '"production"',
    __AVT_ARTICLES__: JSON.stringify(articles),
    __AVT_SERIES_FILES__: JSON.stringify(archivePaths),
    __AVT_DRIVE_HASHES__: JSON.stringify(hashes),
  },
})

// Ship notices for runtime code actually included in this build.
const used = new Set()
for (const { inputs } of Object.values(bundle.metafile.outputs)) {
  for (const [id, { bytesInOutput }] of Object.entries(inputs)) {
    if (bytesInOutput && id.startsWith('node_modules/')) {
      const packageDir = id.match(/^.*node_modules\/(?:@[^/]+\/)?[^/]+/)[0]
      used.add(packageDir)
    }
  }
}
const notices = new Map()
for (const dir of [...used].sort()) {
  const folder = path.join(web, dir)
  const pkg = JSON.parse(read(path.join(folder, 'package.json')))
  const file = readdirSync(folder).find(s => /^(licen[sc]e|copyright)(\.(md|txt))?$/i.test(s))
  let license
  if (file) license = read(path.join(folder, file)).trim()
  // Both icon packages share the Ant Design Icons repository and its MIT notice.
  else if (pkg.name === '@ant-design/icons-svg' && pkg.license === 'MIT') {
    license = read(path.join(web, 'node_modules/@ant-design/icons/LICENSE')).trim()
  } else if (pkg.name === 'is-mobile' && pkg.license === 'MIT') {
    license = read(path.join(folder, 'README.md')).split('## License')[1]?.trim()
      .replaceAll('&lt;', '<').replaceAll('&gt;', '>')
  }
  if (!license) throw Error('Review missing notice for ' + pkg.name)
  notices.set(license, [...notices.get(license) || [], pkg.name + ' ' + pkg.version])
}
const noticesText = ['Agent Video Toolkit', read(path.join(repo, 'LICENSE')).trim(),
  'Bundled dependencies', ...[...notices].map(([license, names]) => names.join(', ') + '\n\n' + license),
].join('\n\n') + '\n'

const payload = new Map([
  ...intro,
  ['.nojekyll', ''], ['index.html', read(path.join(web, 'index.html'))],
  ['assets/mark.svg', read(path.join(web, 'src/mark.svg'))],
  ['assets/library.js', 'globalThis.AVT_LIBRARY=' + JSON.stringify(book) + ';\n'],
  ['licenses.txt', noticesText],
])
for (const file of bundle.outputFiles) payload.set('assets/' + path.basename(file.path), file.contents)

// Render only the public, reviewed Markdown set. Nothing resolves a path supplied by a reader.
payload.set(projectFile, archive)
const example = 'examples/paper-plane.html'
const exampleSource = path.join(web, example)
if (realpathSync(exampleSource) !== exampleSource) throw Error('Expected a regular example inside web/')
const demo = readFileSync(exampleSource)
if (createHash('sha256').update(demo).digest('hex') !== documents['web/' + example]) {
  throw Error('Review the localized browser example before building.')
}
payload.set(example, demo)
const revision = createHash('sha256').update(reviewed).digest('hex')
for (const [lang, pages] of pagesByLanguage) {
  const page = manualPage(lang, pages, groups)
  if (!page.includes('</head>')) throw Error('Missing manual page head')
  payload.set('manuals/' + lang + '.html',
    page.replace('</head>', '<meta name="avt-review" content="' + revision + '">\n</head>'))
}
for (const name of ['reader.css', 'reader.js']) {
  payload.set('manuals/' + name, readFileSync(path.join(web, 'manuals', name)))
}
if (book.items.some(bundledTool)) {
  const content = readFileSync(path.join(repo, reviewPage))
  if (content.length > 512 * 1024) throw Error('Review page is too large for the offline site')
  payload.set(reviewPage, content)
}
for (const { thumbnail } of book.items) {
  if (!thumbnail || payload.has(thumbnail)) continue
  if (!/^benchmarks\/images\/[a-z0-9-]+\.(png|webp)$/.test(thumbnail)) {
    throw Error('Unrecognized thumbnail path: ' + thumbnail)
  }
  const source = path.join(repo, thumbnail)
  if (realpathSync(source) !== source) throw Error('Indirect preview path: ' + thumbnail)
  payload.set(thumbnail, readFileSync(source))
}

const files = existsSync(out) ? readdirSync(out, { recursive: true, withFileTypes: true }) : []
const extra = files.filter(f => !f.isDirectory() && !payload.has(path.relative(out, path.join(f.parentPath, f.name))))
const unowned = extra.filter(f => f.name !== '.DS_Store' && !(f.parentPath === path.join(out, 'benchmarks/images') && /^[a-z0-9-]+\.(png|webp)$/.test(f.name)))
if (unowned.length || files.some(f => f.isSymbolicLink()) || (existsSync(out) && realpathSync(out) !== out)) {
  throw Error('Refusing to replace unrecognized files in docs/. Keep edited documentation in guides/.')
}
if (process.argv.includes('--check')) {
  const changed = [...payload].filter(([file, contents]) => {
    const target = path.join(out, file)
    return !existsSync(target) || !readFileSync(target).equals(Buffer.from(contents))
  }).map(([file]) => file)
  changed.push(...extra.filter(f => f.name !== '.DS_Store').map(f => f.name))
  if (changed.length) throw Error('Stale static site, run npm run build: ' + changed.join(', '))
} else {
  // Avoid publishing a partial build or destroying unrelated documentation.
  const stage = mkdtempSync(path.join(web, '.build-'))
  const backup = path.join(stage, 'backup')
  const next = path.join(stage, 'next')
  for (const [file, contents] of payload) {
    const target = path.join(next, file)
    mkdirSync(path.dirname(target), { recursive: true })
    writeFileSync(target, contents)
  }
  if (existsSync(out)) renameSync(out, backup)
  try {
    renameSync(next, out)
  } catch (error) {
    if (existsSync(backup)) renameSync(backup, out)
    throw error
  }
  rmSync(stage, { recursive: true, force: true })
}
console.log('docs/index.html · ' + book.items.length + ' records · ' + payload.size + ' files')
