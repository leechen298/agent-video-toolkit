// Static shell for the reviewed fragments returned by renderManual.
const languages = { en: 'English', zh: '简体中文', ja: '日本語' }
const locale = { en: 'en', zh: 'zh-CN', ja: 'ja' }
const labels = {
  en: {
    docs: 'Docs', back: 'Library', skip: 'Skip to the manual', language: 'Language',
    topics: 'All manuals', outline: 'On this page', previous: 'Previous', next: 'Next',
    copy: 'Copy', copied: 'Copied', select: 'Text selected. Copy it manually.', table: 'Reference table',
    starter: 'Download template', unpack: 'Unzip the archive, then open <code>README.md</code> in the extracted folder.',
  },
  zh: {
    docs: '手册', back: '工具库', skip: '跳到正文', language: '语言',
    topics: '全部手册', outline: '本篇目录', previous: '上一篇', next: '下一篇',
    copy: '复制', copied: '已复制', select: '已选中文本，请手动复制。', table: '参考表格',
    starter: '下载多集模板', unpack: '解压后，打开文件夹中的 <code>README.zh-CN.md</code>。',
  },
  ja: {
    docs: 'ガイド', back: 'ライブラリ', skip: '本文へ移動', language: '言語',
    topics: 'ガイド一覧', outline: 'このページの目次', previous: '前へ', next: '次へ',
    copy: 'コピー', copied: 'コピー済み', select: '選択したテキストをコピーしてください。', table: '参照表',
    starter: 'テンプレートをダウンロード', unpack: 'ZIP を展開し、フォルダー内の <code>README.ja.md</code> を開きます。',
  },
}

function text(value) {
  if (typeof value !== 'string' || !value.trim()) throw Error('Missing manual label')
  return value.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
}

function icon(path, size = 16) {
  return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${path}"/></svg>`
}

const left = icon('M19 12H5m7-7-7 7 7 7')
const right = icon('M5 12h14m-7-7 7 7-7 7')
const menu = icon('M8 6h13M8 12h13M8 18h13M3 6h.5M3 12h.5M3 18h.5', 18)
const chevron = icon('m6 9 6 6 6-6')
const copy = icon('M9 9h11v11H9zM15 5V4H4v11h1', 15)
const download = icon('M12 3v12m-5-5 5 5 5-5M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4', 18)
const ordinal = i => String(i + 1).padStart(2, '0')

function switches(lang, id) {
  return Object.entries(languages).map(([to, label]) => lang === to
    ? `<span aria-current="page">${label}</span>`
    : `<a hreflang="${locale[to]}" lang="${locale[to]}" href="./${to}.html#${id}">${label}</a>`
  ).join('')
}

export function manualPage(lang, pages, groups) {
  if (!Object.hasOwn(labels, lang) || !Array.isArray(pages) || !pages.length) throw Error('Unknown locale or empty manual list')
  const t = labels[lang]
  const ids = new Set(['reading', 'copy-button', 'series-unpack'])
  const lists = new Map()
  for (const [i, page] of pages.entries()) {
    const { id, group, title, html } = page
    if (typeof id !== 'string' || !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(id) || ids.has(id) ||
        !Object.hasOwn(groups, group) || typeof html !== 'string' || !html.trim()) {
      throw Error('Invalid manual or duplicate ID')
    }
    ids.add(id)
    if (!lists.has(group)) lists.set(group, [])
    lists.get(group).push(`<a href="#${id}"><span aria-hidden="true">${ordinal(i)}</span>${text(title[lang])}</a>`)
  }
  const nav = [...lists].map(([key, links]) =>
    `<section><h2>${text(groups[key][lang])}</h2>${links.join('\n')}</section>`).join('\n')

  function neighbor(item, dir, label, arrow) {
    if (!item) return ''
    return `<a rel="${dir}" href="#${item.id}"><span>${arrow}${label}</span>${text(item.title[lang])}</a>`
  }
  const starter = `
    <div class="series-download">
      <a href="../downloads/series-project.zip" download="series-project.zip" aria-describedby="series-unpack">
        ${download}<span>${text(t.starter)}</span> <small>ZIP</small>
      </a>
      <p id="series-unpack">${t.unpack}</p>
    </div>`
  // All subjects, translations and previous/next links work as ordinary
  // anchors without script. Only the build-time Markdown renderer supplies html.
  const articles = pages.map(({ id, title, group, html }, i) => `<article id="${id}">
    <nav class="languages fallback" aria-label="${t.language}">${switches(lang, id)}</nav>
    <div class="eyebrow">${text(groups[group][lang])}<span>${ordinal(i)} / ${pages.length}</span></div>
    <h1>${text(title[lang])}</h1>${id === 'series-project' ? starter : ''}
    <div class="prose">${html}</div>
    <nav class="neighbors">
      ${neighbor(pages[i - 1], 'prev', t.previous, left)}
      ${neighbor(pages[i + 1], 'next', t.next, right)}
    </nav>
  </article>`).join('\n')
  const home = '../index.html?lang=' + lang

  return `<!doctype html>
<html lang="${locale[lang]}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="referrer" content="no-referrer">
  <meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self'; connect-src 'none'; base-uri 'none'; form-action 'none'">
  <title>${t.docs} · Agent Video Toolkit</title>
  <link rel="icon" href="../assets/mark.svg" type="image/svg+xml">
  <link rel="stylesheet" href="./reader.css">
  <script defer src="./reader.js"></script>
</head>
<body>
<a class="skip" href="#reading">${t.skip}</a>
<header>
  <div class="bar">
    <a href="${home}" class="brand" aria-label="Agent Video Toolkit"><img src="../assets/mark.svg" width="36" height="36" alt=""><span>Agent Video Toolkit</span></a>
    <strong>${t.docs}</strong>
    <nav class="languages" aria-label="${t.language}">${switches(lang, pages[0].id)}</nav>
    <a class="back" href="../index.html#/browse?lang=${lang}">${left}${t.back}</a>
  </div>
</header>
<div class="layout">
  <details class="topics" open>
    <summary>${menu}<b>${t.topics}</b><span></span>${chevron}</summary>
    <nav aria-label="${t.topics}">${nav}</nav>
  </details>
  <main id="reading" data-table="${t.table}">${articles}</main>
  <aside class="outline" hidden>
    <h2>${t.outline}</h2>
    <nav aria-label="${t.outline}"></nav>
  </aside>
</div>
<template id="copy-button"><button type="button" data-success="${t.copied}" data-manual="${t.select}">${copy}<span aria-live="polite">${t.copy}</span></button></template>
</body>
</html>
`
}
