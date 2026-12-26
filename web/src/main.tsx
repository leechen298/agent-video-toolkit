import { useEffect, useMemo, useRef, useState } from 'react'
import type { MouseEvent } from 'react'
import { createRoot } from 'react-dom/client'
import ConfigProvider from 'antd/es/config-provider'
import Button from 'antd/es/button'
import Drawer from 'antd/es/drawer'
import Pagination from 'antd/es/pagination'
import zhCN from 'antd/es/locale/zh_CN'
import enUS from 'antd/es/locale/en_US'
import jaJP from 'antd/es/locale/ja_JP'
import { ArrowUp, Bookmark, Download, Search, X } from 'lucide-react'
import { exportLibrary, filters, hashFor, makeIndex, pageSize, pageSlice, readLanguage, readSaved, routeFromHash, selectRows } from './library.ts'
import type { Library, Locale } from './library.ts'
import { say } from './labels.ts'
import { Card, Shelf, useShelf } from './ui.tsx'
import type { Action } from './ui.tsx'
import { Details } from './details.tsx'
import { Comparison } from './compare.tsx'
import { Facets, Header, Hero, LeftNav, Toolbar } from './navigation.tsx'
import { startHref, startRoute, startTitle } from './start.ts'
import { Home } from './home.tsx'
import { homeHref, isHome } from './firstFilm.ts'
import { StartView } from './startView.tsx'

declare global {
  var AVT_LIBRARY: Library | undefined
}

const store = (key: string, value?: string) => {
  try {
    if (value !== undefined) localStorage.setItem('avt:' + key, value)
    return localStorage.getItem('avt:' + key)
  } catch { return null }
}
const locales = { en: enUS, zh: zhCN, ja: jaJP }
function readRoute() {
  const start = startRoute(location.hash)
  const route = routeFromHash(location.hash,
    readLanguage(new URLSearchParams(location.search).get('lang'), readLanguage(store('lang'))))
  return { ...route, home: isHome(location.hash), lang: start?.lang ?? route.lang, start: start?.step }
}
const toTop = () => window.scrollTo({ top: 0 })
function downloadLibrary(book: Library) {
  const url = URL.createObjectURL(exportLibrary(book))
  const link = document.createElement('a')
  link.href = url
  link.download = 'agent-video-toolkit-v' + book.version + '.json'
  document.body.append(link)
  link.click()
  link.remove()
  setTimeout(() => URL.revokeObjectURL(url), 15000)
}
const resultStart = () => document.querySelector('.toolbar')?.scrollIntoView({ block: 'start' })

function useRoute() {
  const [route, setRoute] = useState(readRoute)
  const closingLocale = useRef<Locale | undefined>(undefined)
  useEffect(() => {
    const read = () => {
      const next = readRoute()
      if (closingLocale.current && closingLocale.current !== next.lang) {
        next.lang = closingLocale.current
        history.replaceState(history.state, '', hashFor(next))
      }
      closingLocale.current = undefined
      setRoute(next)
    }
    window.addEventListener('hashchange', read)
    return () => window.removeEventListener('hashchange', read)
  }, [])
  const go: Action = (change, mode = 'push') => {
    const filtering = Object.keys(filters).some(k => k in change)
    const next = { ...route, home: false, start: undefined, ...(filtering ? { page: 1 } : {}), ...change }
    const hash = hashFor(next)
    if (hash !== location.hash) {
      const replace = mode === 'replace'
      // A shared detail URL may have no library page to go back to in this tab.
      const depth = history.state?.from || 0
      const from = mode === 'open' && (!route.detail || depth) ? depth + 1 : (replace ? depth : 0)
      history[replace ? 'replaceState' : 'pushState']({ from }, '', hash)
      setRoute(next)
    }
    if (filtering && (change.q === undefined || mode === 'push')) toTop()
    else if (change.page) resultStart()
  }
  const visitStart = (e: MouseEvent<HTMLAnchorElement>) => {
    if (e.button !== 0 || e.metaKey || e.ctrlKey || e.altKey || e.shiftKey) return
    const hash = e.currentTarget.hash
    if (!startRoute(hash)) return
    e.preventDefault()
    if (hash === location.hash) return
    const depth = history.state?.from || 0
    history.pushState({ from: !route.start || depth ? depth + 1 : 0 }, '', hash)
    setRoute(readRoute())
  }
  const close = () => {
    if (history.state?.from) {
      closingLocale.current = route.lang
      history.go(-history.state.from)
    } else go({ detail: '' }, 'replace')
  }
  const language = (lang: Locale) => {
    store('lang', lang)
    if (route.home || route.start) {
      history.replaceState(history.state, '', route.start ? startHref(lang, route.start) : homeHref(lang))
      setRoute(readRoute())
    } else go({ lang }, 'replace')
  }
  return { route, go, close, language, visitStart }
}

function Empty() {
  const { route, t, saved, go } = useShelf()
  const emptyShelf = route.saved && !saved.size
  return <div className="empty">
    {emptyShelf ? <Bookmark size={35} /> : <Search size={35} />}
    <h3>{emptyShelf ? t('Your bookmarks are empty', '还没有收藏', 'ブックマークはまだありません') : t('No matching entries', '没有找到匹配的条目', '一致する項目がありません')}</h3>
    <p>{emptyShelf
      ? t('Use the bookmark icon on an entry to save it in this browser.', '点击条目右上角的书签，在当前浏览器中收藏。', '項目の右上にあるブックマークを押すと、このブラウザに保存できます。')
      : t('Try a shorter query or remove a filter.', '试试更短的关键词，或减少筛选条件。', 'キーワードを短くするか、絞り込み条件を減らしてください。')}</p>
    <Button onClick={() => go(filters)}>{emptyShelf ? t('Explore the library', '查看全部内容', 'すべての項目を見る') : t('Reset search and filters', '重置搜索和筛选', '検索と絞り込みをリセット')}</Button>
  </div>
}

function LibraryApp({ book }: { book: Library }) {
  const index = useMemo(() => makeIndex(book), [book])
  const { route, go, close, language, visitStart } = useRoute()
  const previousStart = useRef(route.start)
  const [panel, show] = useState<'menu' | 'filter' | ''>('')
  // Ant Design mounts drawers as siblings of the app. Hide controls behind
  // them from keyboard and assistive navigation until the drawer closes.
  const modal = !!(panel || route.detail)
  useEffect(() => {
    const app = document.getElementById('root')!
    app.inert = modal
    return () => { app.inert = false }
  }, [modal])
  const [saved, setSaved] = useState(() => readSaved(store('saved'), index))
  const [temporary, setTemporary] = useState(false)
  const input = useRef<HTMLInputElement>(null)
  const t = say(route.lang)
  const results = selectRows(index, route, saved)
  const { page, visible } = pageSlice(results, route.page)
  const save = (key: string) => {
    const next = new Set(saved)
    if (next.has(key)) next.delete(key)
    else next.add(key)
    const serialized = JSON.stringify([...next])
    setTemporary(store('saved', serialized) !== serialized)
    setSaved(next)
  }
  useEffect(() => {
    if (route.start || route.home) show('')
    else if (previousStart.current) document.getElementById('start-link')?.focus({ preventScroll: true })
    previousStart.current = route.start
  }, [route.start, route.home])
  useEffect(() => { toTop() }, [route.home])
  useEffect(() => {
    if (route.start || route.home) return
    const onKey = (e: KeyboardEvent) => {
      if (e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey || e.key !== '/' || e.isComposing || panel || route.detail) return
      const active = e.target as HTMLElement
      if (active instanceof HTMLInputElement || active instanceof HTMLTextAreaElement || active.isContentEditable) return
      e.preventDefault()
      input.current?.focus()
      input.current?.select()
      toTop()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [route.detail, route.start, route.home, panel])
  useEffect(() => {
    document.documentElement.lang = route.lang === 'zh' ? 'zh-CN' : route.lang
    const title = route.home ? t('Make your first video', '制作第一条视频', '初めての動画制作') : route.start ? startTitle(route.lang) :
      index.byId.get(route.detail)?.item.title[route.lang] || say(route.lang)('Library', '视频制作工具库', '映像制作ツール集')
    document.title = title + ' · Agent Video Toolkit'
  }, [index, route.lang, route.detail, route.start, route.home])
  return <ConfigProvider
    locale={locales[route.lang]}
    button={{ autoInsertSpace: false }}
    theme={{
      token: {
        colorPrimary: '#c94714', colorText: '#20242d', colorTextPlaceholder: '#495260',
        colorBorder: '#dfe2e7', colorBgContainer: '#fff', borderRadius: 8, controlHeight: 34,
        fontSize: 14, fontFamily: 'inherit',
      },
      components: { Select: { optionSelectedBg: '#fff0e8' } },
    }}>
    <Shelf.Provider value={{ index, route, go, saved, save, language }}>
      {route.home ? <Home/> : route.start ? <StartView step={route.start} visit={visitStart} close={close}/> : <>
      <a className="skip" href="#results" onClick={e => { e.preventDefault(); document.getElementById('results')?.focus() }}>{t('Skip to results', '跳到结果', '検索結果へ移動')}</a>
      <Header openMenu={() => show('menu')} />
      <div className="limit shell">
        <aside className="sidebar"><LeftNav /></aside>
        <main>
          <Hero inputRef={input} visitStart={visitStart} />
          {temporary && <p role="status">{t('Bookmarks only last until you close this page because browser storage is restricted.', '此浏览器无法保存收藏。收藏仅在本次打开期间有效。', 'このブラウザでは保存が制限されているため、ブックマークはページを閉じると消えます。')}</p>}
          {route.saved && <Comparison />}
          <Toolbar count={results.length} onOpenFilters={() => show('filter')} />
          <div className={'results ' + route.view} id="results" tabIndex={-1}>
            {visible.map(row => <Card key={row.item.id} row={row} />)}
          </div>
          {!results.length && <Empty />}
          {results.length > pageSize && <div className="paging">
            <Pagination current={page} total={results.length} pageSize={pageSize}
              showLessItems showSizeChanger={false} onChange={page => go({ page })} />
          </div>}
          <footer>
            <span>Agent Video Toolkit <i/> <a href="./licenses.txt" rel="noopener" target="_blank">{t('Licenses', '许可与致谢', 'ライセンス')}</a></span>
            <button onClick={() => downloadLibrary(book)}>
              <Download size={14}/>{t('Export library', '导出全部条目', '全項目を出力')} · JSON
            </button>
            <button onClick={toTop}>{t('Top', '回到顶部', '上へ')} <ArrowUp size={14}/></button>
          </footer>
        </main>
      </div>
      <Drawer className="mobile-panel" open={!!panel} placement="left" size="min(86vw, 360px)" destroyOnHidden
        title={panel === 'menu' ? t('Browse', '分类浏览', '分類から探す') : t('Filters', '筛选', '絞り込み')}
        closable={{ 'aria-label': t('Close', '关闭', '閉じる') }} closeIcon={<X size={18}/>} onClose={() => show('')}
        footer={panel === 'filter' && <div className="panel-actions">
          <Button onClick={() => go({ type: '', platform: '', evidence: '', cost: '', verdict: '' })}>{t('Clear', '清除', '解除')}</Button>
          <Button type="primary" onClick={() => show('')}>{t('Show results', '查看结果', '結果を見る')} · {results.length}</Button>
        </div>}>
        {panel === 'menu' ? <LeftNav done={() => show('')}/> : <Facets />}
      </Drawer>
      <Details close={close} />
      </>}
    </Shelf.Provider>
  </ConfigProvider>
}

const root = createRoot(document.getElementById('root')!)
if (globalThis.AVT_LIBRARY?.version === 1) root.render(<LibraryApp book={globalThis.AVT_LIBRARY} />)
else root.render(<p role="alert">Keep the assets folder next to index.html. <span lang="zh-CN">请保留完整的 docs 目录。</span> <span lang="ja">docs フォルダを丸ごと保管してください。</span></p>)
