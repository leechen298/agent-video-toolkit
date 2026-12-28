// Build-time only. The page shell supplies the title and language navigation.
import fs from 'node:fs'
import path from 'node:path'
import { isIP } from 'node:net'
import MarkdownIt from 'markdown-it'
import { repoURL, reviewPage } from '../src/library.ts'

const locales = ['en', 'zh', 'ja']
// Screen paths in prose and examples as well as links. Keep any diagnostic
// independent of the matched path or the checkout's absolute location.
const localPath = /(?:^|[\s"'(=:\x60])(?:\/(?:users|home|root|private|var\/folders|tmp)\/|~\/|[a-z]:[/\\]|file:\/\/)/i
const md = new MarkdownIt({ html: false, linkify: false, typographer: false })
const validate = md.validateLink
md.validateLink = href => {
  // Fail the build on a forbidden protocol instead of silently leaving a broken link.
  if (!validate(href)) throw Error('Unsafe manual link')
  return true
}

function registry(manuals) {
  const pages = new Map()
  const ids = new Set()
  for (const { id, source } of manuals) {
    if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(id) || ids.has(id)) throw Error('Invalid manual ID')
    ids.add(id)
    for (const lang of locales) {
      const file = source[lang]
      if (typeof file !== 'string' || !file.endsWith('.md') || pages.has(file)) {
        throw Error('Invalid or duplicated manual source')
      }
      pages.set(file, { id, lang })
    }
  }
  return pages
}

// Only read the selected, registered Markdown file. Other repository paths
// need existence and type checks, never a copy into the static output.
function inspect(root, file) {
  let name = root
  let stat
  for (const part of file.split('/')) {
    if (!part || part.startsWith('.') || /[\\:?#%\x00-\x1f\x7f]/.test(part) ||
        ['node_modules', 'output', '__pycache__'].includes(part.toLowerCase())) {
      throw Error('Unsafe repository path in manual')
    }
    name = path.join(name, part)
    stat = fs.lstatSync(name, { throwIfNoEntry: false })
    if (!stat || !(stat.isDirectory() || stat.isFile())) throw Error('Missing or indirect manual path')
  }
  return { name, stat }
}

function publicUrl(href, decoded) {
  const url = new URL(href)
  const host = url.hostname.replace(/\.$/, '')
  if (url.username || url.password || url.port === '0' || isIP(host) ||
      !host.includes('.') || /\.(?:local|lan|internal|localhost)$/.test(host) ||
      !host.split('.').every(part => /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(part)) ||
      /[\\\x00-\x1f\x7f]/.test(decoded) || localPath.test(decoded) ||
      /[?&](?:token|key|sig|signature|x-amz-signature|x-goog-signature|auth|session|credential)=/i.test(decoded)) {
    throw Error('Expected a public HTTPS link')
  }
  return href
}

function destination(href, { root, source, lang, pages }) {
  const decoded = decodeURIComponent(href)
  if (/^https:\/\/[^/]/i.test(href)) return publicUrl(href, decoded)
  if (!decoded || decoded.startsWith('/') || /[\\:?\x00-\x1f\x7f]/.test(decoded) ||
      /%(?:25|2e|2f|5c)/i.test(href)) throw Error('Unsafe relative manual link')

  const [relative, fragment] = decoded.split(/#(.*)/s)
  const file = relative ? path.posix.join(path.posix.dirname(source), relative).replace(/\/$/, '') : source
  // A clean build need not have a pre-existing docs/ folder.
  if (file === 'docs/index.html') return '../index.html?lang=' + lang
  if (file === 'docs/licenses.txt') return '../licenses.txt'
  const { stat } = inspect(root, file)
  if (file === 'LICENSE') return '../licenses.txt'
  if (file === reviewPage) return '../tools/video-review/index.html?lang=' + lang
  const home = /^README(?:\.(zh-CN|ja))?\.md$/.exec(file)
  if (home) return '../index.html?lang=' + ({'zh-CN': 'zh', ja: 'ja'}[home[1]] ?? lang)
  const page = pages.get(file)
  if (page) {
    // The default source name in a translated document denotes the same
    // topic in the current reader. Explicit locale suffixes override that.
    const to = page.lang === 'en' ? lang : page.lang
    return (to === lang ? '' : './' + to + '.html') + '#' + page.id
  }
  const kind = stat.isDirectory() ? '/tree/main/' : '/blob/main/'
  return repoURL + kind + file.split('/').map(encodeURIComponent).join('/') +
    (fragment ? '#' + encodeURIComponent(fragment) : '')
}

function switcher(tokens, start) {
  if (tokens[start]?.type !== 'paragraph_open') return false
  const children = tokens[start + 1]?.children ?? []
  const text = children.filter(t => t.type === 'text').map(t => t.content).join('')
  return /^English\s*·\s*简体中文\s*·\s*(?:繁體中文\s*·\s*)?日本語(?:\s*·|$)/u.test(text) &&
    children.filter(t => t.type === 'link_open').length >= 2
}

export function renderManual(repo, manual, lang, manuals) {
  const root = fs.realpathSync(repo)
  const pages = registry(manuals)
  const source = manual.source[lang]
  const approved = pages.get(source)
  if (!approved || approved.lang !== lang || approved.id !== manual.id) throw Error('Unregistered manual')
  const { name, stat } = inspect(root, source)
  if (!stat.isFile() || stat.size > 4 * 1024 * 1024) throw Error('Invalid manual file')
  const text = new TextDecoder('utf-8', { fatal: true }).decode(fs.readFileSync(name))
  if (localPath.test(text)) throw Error('Private path in manual')
  const tokens = md.parse(text, {})
  const context = { root, source, lang, pages }
  for (const block of tokens) {
    for (const token of block.children ?? []) {
      if (token.type === 'image') throw Error('Images are not allowed in offline manuals')
      if (token.type !== 'link_open') continue
      const sourceHref = token.attrGet('href')
      const href = destination(sourceHref, context)
      // Only a relative, inspected source path can name a file in the checkout.
      // Never infer local file access from an author's external link.
      if (!/^https:/i.test(sourceHref) && href.startsWith(repoURL + '/')) {
        token.attrSet('data-checkout', href.slice(repoURL.length).replace(/^\/(?:blob|tree)\/main\//, ''))
      }
      token.attrSet('href', href)
      if (/^https:/i.test(href)) {
        token.attrSet('target', '_blank')
        token.attrSet('rel', 'noopener noreferrer')
      }
    }
  }

  // Markdown headings and paragraphs each consist of open / inline / close
  // tokens. Never strip lines from code blocks or tables using source regexes.
  const before = switcher(tokens, 0)
  const title = before ? 3 : 0
  if (tokens[title]?.tag !== 'h1' || tokens[title].type !== 'heading_open' ||
      tokens.slice(title + 3).some(t => t.tag === 'h1')) throw Error('Expected one leading manual title')
  const first = before || switcher(tokens, 3) ? 6 : 3
  return md.renderer.render(tokens.slice(first), md.options, {})
}
