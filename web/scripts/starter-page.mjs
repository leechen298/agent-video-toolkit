// The standalone template has no runtime dependency on the website or Python.
// Render exactly the reviewed beginner manual, with offline navigation and no JS.
import { lstatSync, readFileSync, writeFileSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { manuals } from '../src/manuals.ts'
import { renderManual } from './markdown.mjs'

const file = 'templates/series-project/START-HERE.html'
const headings = {en:'English', zh:'简体中文', ja:'日本語'}
const locale = {en:'en', zh:'zh-CN', ja:'ja'}
const css = `
*{box-sizing:border-box}
body{background:#f7f8fc;color:#162644;font:17px/1.68 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;margin:0}
nav,article{max-width:830px;margin:auto;padding:1.1rem clamp(1rem,5vw,3rem)}
nav{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:.8rem;border-bottom:1px solid #cfd6e4}
nav div{display:flex;flex-wrap:wrap;gap:1rem}
nav b{font-size:.9rem;letter-spacing:.025em}
nav a{font-size:.94rem;display:inline-block;padding:.35rem 0}
a{color:#1252ac;text-underline-offset:.2em;overflow-wrap:anywhere}
a:focus-visible{outline:3px solid #db6200;outline-offset:4px}
article{overflow-wrap:anywhere;scroll-margin-top:6rem;padding-bottom:5rem}
h1,h2,h3{line-height:1.3;text-wrap:balance}
h1{font-size:clamp(2.1rem,6.2vw,3.5rem);letter-spacing:-.025em;margin:1.3rem 0}
h2{margin:2.4rem 0 .6rem;padding-top:1.5rem;border-top:1px solid #d1dae9;font-size:1.45rem}
h3{font-size:1.12rem;margin-top:1.75rem}
strong{color:#0f294d}
li{margin:.45rem 0}
ul,ol{padding-left:1.4rem}
code{font: .88em/1.5 ui-monospace,Consolas,monospace;background:#e7ecf5;border-radius:.3rem;padding:.12em .3em}
pre,blockquote{background:white;padding:.9rem 1.1rem;margin:1rem 0;border:1px solid #d4dded;border-left:4px solid #386dd2;border-radius:.38rem;white-space:pre-wrap;user-select:all}
pre code{padding:0;background:none;white-space:pre-wrap}
blockquote{white-space:normal}
blockquote p{margin:0}
table{display:block;overflow:auto;border-collapse:collapse}
th,td{text-align:left;padding:.6em;border:1px solid #cfd7e5}
article[lang=ja],article[lang=zh-CN]{line-height:1.82}
article{display:none}article:target,#en{display:block}
#zh:target ~ #en,#ja:target ~ #en{display:none}
@media print{body{background:#fff;font-size:11pt}nav{display:none}h2{break-after:avoid}blockquote{break-inside:avoid}}
`
export function starterPage(repo) {
  const manual = manuals.find(topic => topic.id === 'first-animation')
  const nav = Object.keys(headings).map(lang =>
    '<a href="#'+lang+'" lang="'+locale[lang]+'">'+headings[lang]+'</a>').join('')
  // The order lets :target show exactly one language even without :has() or JS.
  const parts = ['zh','ja','en'].map(lang => {
    const body = renderManual(repo,manual,lang,manuals).replace(/href="([^"]+)"/g, (_, href) => {
      if (href.startsWith('https://')) return 'href="'+href+'"'
      const topic = manuals.find(t => '#'+t.id === href)
      if (topic?.source[lang].startsWith('templates/series-project/')) {
        return 'href="./'+path.basename(topic.source[lang])+'"'
      }
      throw Error('The first steps must work inside the standalone starter. Check link '+href)
    })
    return '<article id="'+lang+'" lang="'+locale[lang]+'"><h1>'+manual.title[lang]+'</h1>\n'+body+'</article>'
  })
  return '<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n'+
    '<meta name="referrer" content="no-referrer"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">\n'+
    '<title>Agent Video Toolkit · Start here · 制作入门 · 入門</title><style>'+css+'</style></head>\n'+
    '<body><nav><b>Agent Video Toolkit</b><div>'+nav+'</div></nav>\n<main>'+parts.join('\n')+'</main></body></html>\n'
}

export function verifyStarterPage(repo) {
  if (readFileSync(path.join(repo,file),'utf8') !== starterPage(repo)) {
    throw Error('Standalone guide changed. From web, run node scripts/starter-page.mjs --write and review the starter again.')
  }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const repo = fileURLToPath(new URL('../../',import.meta.url))
  const out = path.join(repo,file)
  if (process.argv[2] === '--write') {
    const info = lstatSync(out,{throwIfNoEntry:false})
    if (info && (!info.isFile() || info.nlink !== 1)) throw Error('Expected a plain output file')
    writeFileSync(out,starterPage(repo))
  } else verifyStarterPage(repo)
}
