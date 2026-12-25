// Progressive enhancement. Every manual, topic and language link is in the HTML.
(() => {
  'use strict'
  const main = document.querySelector('main')
  // In a checkout, open the same inspected source paths as the catalog does.
  // A hosted handbook keeps its GitHub links. No source is loaded on page view.
  if (location.protocol === 'file:') {
    for (const link of main.querySelectorAll('a[data-checkout]')) {
      const source = link.dataset.checkout
      if (!source || source.split('/').some(part =>
        !part || part.startsWith('.') || /[:?\\]|%(?:25|2e|2f|5c)/i.test(part))) continue
      link.setAttribute('href', '../../' + source)
    }
  }
  const articles = Array.from(main.querySelectorAll('article'))
  const topics = document.querySelector('.topics')
  const summary = topics.querySelector('summary')
  const topicLinks = topics.querySelectorAll('nav a')
  const languages = document.querySelectorAll('.bar .languages a')
  const outline = document.querySelector('.outline')
  const side = outline.querySelector('nav')
  const narrow = matchMedia('(max-width: 840px)')
  const title = document.title
  const routes = new Map()
  let current, headings = [], pending = false

  function codeBlock(pre) {
    const code = pre.querySelector('code')
    const sample = document.createElement('div')
    const bar = document.createElement('div')
    const button = document.getElementById('copy-button').content.firstElementChild.cloneNode(true)
    const status = button.querySelector('span')
    const original = status.textContent
    let reset
    sample.className = 'sample'
    bar.className = 'code-bar'
    const language = code?.className.match(/\blanguage-([a-z0-9+#-]+)/i)?.[1]
    bar.textContent = language || ''
    button.addEventListener('click', async () => {
      clearTimeout(reset)
      const source = code || pre
      try {
        await navigator.clipboard.writeText(source.textContent.replace(/\n$/, ''))
        status.textContent = button.dataset.success
      } catch {
        const contents = document.createRange()
        contents.selectNodeContents(source)
        const selection = window.getSelection()
        selection.removeAllRanges()
        selection.addRange(contents)
        status.textContent = button.dataset.manual
      }
      reset = setTimeout(() => { status.textContent = original }, 2400)
    })
    bar.append(button)
    pre.before(sample)
    sample.append(bar, pre)
  }

  for (const article of articles) {
    routes.set(article.id, { article, target: article })
    article.tabIndex = -1
    // Stable positions keep section links independent of translated headings.
    article.querySelectorAll('h2').forEach((heading, i) => {
      heading.id = article.id + '--' + (i + 1)
      heading.tabIndex = -1
      routes.set(heading.id, { article, target: heading })
    })
    for (const pre of article.querySelectorAll('pre')) codeBlock(pre)
    for (const table of article.querySelectorAll('table')) {
      const box = document.createElement('div')
      box.className = 'table'
      box.setAttribute('role', 'region')
      box.setAttribute('aria-label', main.dataset.table)
      table.before(box)
      box.append(table)
    }
  }

  function measure() {
    for (const el of current.querySelectorAll('pre,.table')) {
      if (el.scrollWidth > el.clientWidth) el.tabIndex = 0
      else el.removeAttribute('tabindex')
    }
  }

  function markSection() {
    pending = false
    const limit = Math.max(140, Math.min(innerHeight / 3, 220))
    let active = -1
    headings.forEach((heading, i) => {
      if (heading.getBoundingClientRect().top <= limit) active = i
    })
    if (window.scrollY > 0 && window.scrollY + innerHeight >= document.documentElement.scrollHeight - 1) {
      active = headings.length - 1
    }
    const previous = side.querySelector('[aria-current]')
    const next = side.children[active]
    if (previous !== next) {
      previous?.removeAttribute('aria-current')
      next?.setAttribute('aria-current', 'location')
    }
  }

  function revealTopic() {
    const link = topics.querySelector('[aria-current]')
    if (!topics.open || !link) return
    const list = link.closest('nav')
    if (link.offsetTop < list.scrollTop || link.offsetTop + link.offsetHeight > list.scrollTop + list.clientHeight) {
      list.scrollTop = link.offsetTop - list.clientHeight / 2
    }
  }

  function navigate(move) {
    const { article, target } = routes.get(location.hash.slice(1)) || routes.get(articles[0].id)
    if (narrow.matches) topics.open = false
    if (article !== current) {
      current = article
      for (const page of articles) page.hidden = page !== article
      const name = article.querySelector('h1').textContent
      summary.querySelector('span').textContent = name
      document.title = name + ' · ' + title
      document.querySelector('.skip').hash = article.id
      for (const link of topicLinks) {
        if (link.hash === '#' + article.id) link.setAttribute('aria-current', 'page')
        else link.removeAttribute('aria-current')
      }
      revealTopic()
      headings = Array.from(article.querySelectorAll('h2'))
      side.replaceChildren()
      for (const heading of headings) {
        const anchor = document.createElement('a')
        anchor.href = '#' + heading.id
        anchor.textContent = heading.textContent
        side.append(anchor)
      }
      outline.hidden = !headings.length
      measure()
    }
    for (const link of languages) link.hash = target.id
    if (move) {
      target.focus({ preventScroll: true })
      target.scrollIntoView({ block: 'start' })
    }
    markSection()
  }

  const adjustMenu = () => { topics.open = !narrow.matches }
  topics.addEventListener('toggle', revealTopic)
  narrow.addEventListener('change', () => {
    adjustMenu()
    const target = routes.get(location.hash.slice(1))?.target
    if (target && target !== current) {
      const { top, bottom } = target.getBoundingClientRect()
      if (top < 130 && bottom > 60) target.scrollIntoView({ block: 'start' })
    }
  })
  adjustMenu()
  document.documentElement.classList.add('interactive')
  navigate(Boolean(location.hash))
  window.addEventListener('hashchange', () => navigate(true))
  window.addEventListener('resize', measure)
  window.addEventListener('scroll', () => {
    if (!pending) {
      pending = true
      requestAnimationFrame(markSection)
    }
  }, { passive: true })
  document.addEventListener('click', event => {
    if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return
    const anchor = event.target.closest('a')
    if (anchor && anchor.getAttribute('href') === location.hash) navigate(true)
    if (narrow.matches && !topics.contains(event.target)) topics.open = false
  })
  document.addEventListener('focusin', event => {
    if (narrow.matches && !topics.contains(event.target)) topics.open = false
  })
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && narrow.matches && topics.open) {
      topics.open = false
      summary.focus()
    }
  })
})()
