import { useState } from 'react'
import type { MouseEventHandler, Ref } from 'react'
import GithubOutlined from '@ant-design/icons/es/icons/GithubOutlined'
import Select from 'antd/es/select'
import {
  ArrowRight, ArrowUpRight, Bookmark, BookOpen, ChevronDown, ChevronLeft, ChevronRight, FolderTree,
  Grid2X2, LayoutGrid, ListFilter, Menu, Rows3, Search, SlidersHorizontal, X,
} from 'lucide-react'
import { collection, findings, platformLabel, pricing, proof, typeLabel } from './labels.ts'
import { costs, counts, evidence, filters, hashFor, initial, kinds, repoURL, selectRows, suggestions, verdicts } from './library.ts'
import type { Filters } from './library.ts'
import { manualHref } from './manuals.ts'
import { startHref, startTitle } from './start.ts'
import { kindIcons, LanguagePicker, ResourceLink, stageIcons, useShelf } from './ui.tsx'

export function Header({ openMenu }: { openMenu: () => void }) {
  const { go, route, lang, saved, t } = useShelf()
  return <header className="topbar">
    <div className="limit bar-content">
      <button className="menu icon-button" onClick={openMenu} aria-label={t('Open navigation', '展开导航', 'ナビゲーションを開く')}><Menu size={21} /></button>
      <a className="brand" href={hashFor({ ...initial, lang })}
        onClick={e => {
          if (!e.metaKey && !e.altKey && !e.ctrlKey && !e.shiftKey) {
            e.preventDefault()
            go({ ...initial, lang })
            window.scrollTo(0, 0)
          }
        }}>
        <img src="./assets/mark.svg" width="36" height="36" alt=""/>
        <span>Agent Video Toolkit</span>
      </a>
      <nav className="top-actions">
        <a className="manual-link" href={manualHref(lang)}>
          <BookOpen size={17} aria-hidden/>{t('Docs', '手册', 'ガイド')}
        </a>
        <button className="saved" onClick={() => go({ ...filters, saved: !route.saved })} aria-pressed={route.saved}
          title={t('Bookmarks and comparisons', '打开收藏和对比', 'ブックマークと比較を開く')}
          aria-label={t('Bookmarks', '我的收藏', 'ブックマーク') + ' ' + saved.size}>
          <Bookmark size={17} fill={route.saved ? 'currentColor' : 'none'} />
          <span>{t('Bookmarks', '我的收藏', 'ブックマーク')}</span><b>{saved.size}</b>
        </button>
        <i className="divider" />
        <LanguagePicker />
        <a className="github" href={repoURL} target="_blank" rel="noopener noreferrer" aria-label="GitHub">
          <GithubOutlined /><span>GitHub</span><ArrowUpRight size={14} />
        </a>
      </nav>
    </div>
  </header>
}

export function LeftNav({ done }: { done?: () => void }) {
  const { index, route, lang, go, saved, t } = useShelf()
  const kindCounts = counts(selectRows(index, { ...route, kind: '' }, saved))
  const stageCounts = counts(selectRows(index, { ...route, category: '' }, saved))
  return <nav className="navigation" aria-label={t('Browse by section', '分类浏览', '分類から探す')}>
    {done && <a className="manual-link" href={manualHref(lang)}>
      <BookOpen size={18} aria-hidden/>{t('Docs', '手册', 'ガイド')}<ChevronRight size={16} aria-hidden/>
    </a>}
    <div className="group-label">{t('Collections', '内容分类', 'コンテンツ')}</div>
    {(['', ...kinds] as const).map(kind => {
      const Icon = kind ? kindIcons[kind] : LayoutGrid
      const count = kindCounts.get(kind) || 0
      return <button key={kind} aria-pressed={route.kind === kind}
        onClick={() => { go({ kind }); done?.() }}>
        <Icon /><span>{kind ? collection[kind][lang] : t('All entries', '全部内容', 'すべての項目')}</span>
        <small>{count}</small>
      </button>
    })}
    <div className="nav-rule" />
    <div className="group-label">
      {t('Production stages', '制作阶段', '制作工程')}
      {route.category && <button className="clear" onClick={() => go({ category: '' })}>{t('Clear', '清除', '解除')}</button>}
    </div>
    {[...index.categories].map(([id, title]) => {
      const Icon = stageIcons[id] || Grid2X2
      const count = stageCounts.get(id) || 0
      const active = route.category === id
      return <button key={id} className={count ? 'stage' : 'stage dim'} aria-pressed={active}
        onClick={() => { go({ category: active ? '' : id }); done?.() }}>
        <Icon /><span>{title[lang]}</span><small>{count}</small>
      </button>
    })}
  </nav>
}

function Viewport() {
  const { lang, index, t } = useShelf()
  const [frame, show] = useState(0)
  const count = index.previews.length
  if (!count) return null
  const item = index.previews[frame]
  const num = (i: number) => String(i).padStart(2, '0')
  return <div className="viewport">
    <div className="grid-plane" aria-hidden />
    <div className="reticle" aria-hidden><i/><i/><i/><i/></div>
    <span className="viewport-label"><i/>{t('TEST PREVIEW', '实测预览', '検証画像')}</span>
    <div className="frame-counter">{num(frame + 1)}<span> / </span>{num(count)}</div>
    <ResourceLink className="frame-image" id={item.id}>
      <img key={item.id} src={'./' + item.thumbnail} alt="" fetchPriority="high"/>
      <span aria-live="polite">{item.title[lang]} <ArrowUpRight size={14}/></span>
    </ResourceLink>
    {count > 1 && <div className="frame-navigation">
      <button onClick={() => show((frame + count - 1) % count)} aria-label={t('Previous test', '上一张实测', '前の検証画像')}><ChevronLeft size={16}/></button>
      <button onClick={() => show((frame + 1) % count)} aria-label={t('Next test', '下一张实测', '次の検証画像')}><ChevronRight size={16}/></button>
    </div>}
  </div>
}

function GuideStart() {
  const { index, t, lang } = useShelf()
  const first = index.guides[0]
  if (!first) return null
  return <ResourceLink className="guide-start" id={first.id}>
    <span><BookOpen size={17}/>{t(index.guides.length + ' chapters', '共 ' + index.guides.length + ' 篇', '全' + index.guides.length + '章')}</span>
    <strong>{t('Start at chapter one', '从第一篇开始', '第1章から読む')} <ChevronRight size={17}/></strong>
    <p>{first.title[lang]}</p>
  </ResourceLink>
}

export function Hero({ inputRef, visitStart }: { inputRef: Ref<HTMLInputElement>; visitStart: MouseEventHandler<HTMLAnchorElement> }) {
  const { route, index, lang, saved, go, t } = useShelf()
  const { q, saved: bookmarks, kind } = route
  const choices = [
    'Blender', 'FFmpeg', 'glTF', t('Rendering', '渲染', 'レンダリング'), t('Ocean', '海水', '海面'), t('Materials', '材质', '素材'),
    'GLB', t('Check', '检查', '検査'), t('Audio', '音频', '音声'), t('Editing', '剪辑', '編集'),
  ]
  const options = suggestions(index, route, saved, choices)
  return <><section className={bookmarks ? 'hero saved-hero' : 'hero'}>
    <div className="hero-content">
      <h1>{bookmarks ? t('Bookmarks', '我的收藏', 'ブックマーク') : kind ? collection[kind][lang] : t('Video production toolkit', '视频制作工具库', '映像制作ツール集')}</h1>
      <div className="searchbox" role="search">
        <Search size={20} />
        <input ref={inputRef} value={q} maxLength={200} autoCapitalize="off" autoComplete="off" spellCheck="false"
          aria-label={t('Search entries', '搜索条目', '項目を検索')}
          placeholder={bookmarks ? t('Search your bookmarks', '在收藏中搜索', 'ブックマーク内を検索') :
            kind ? t('Search ' + collection[kind].en.toLowerCase(), '在' + collection[kind].zh + '中搜索', collection[kind].ja + 'を検索') :
              t('Search tools, recipes or tests…', '搜索工具、模型、制作方案或实测…', 'ツール、素材、検証結果を検索…')}
          onKeyDown={e => {
            if (e.nativeEvent.isComposing) return
            if (e.key === 'Escape') {
              if (q) go({ q: '' }, 'replace')
              else e.currentTarget.blur()
            }
            if (e.key === 'Enter') document.querySelector<HTMLAnchorElement>('.card h3 a')?.focus()
          }}
          onChange={e => go({ q: e.target.value }, 'replace')} />
        {q ? <button onClick={() => go({ q: '' }, 'replace')} aria-label={t('Clear search', '清空搜索', '検索をクリア')}><X size={17} /></button> : <kbd>/</kbd>}
      </div>
      <div className="suggestions">
        {options.length ? <><span>{t('Try', '快速查找', '検索例')}</span>
          {options.map(q => <button key={q} onClick={() => go({ q })}>{q}</button>)}</>
          : <span>{t('Try combining multiple keywords', '可用多个关键词组合搜索', '複数のキーワードで検索できます')}</span>}
      </div>
    </div>
    {!bookmarks && (kind === 'guide' ? <GuideStart /> : <Viewport />)}
  </section>
  {!bookmarks && !kind && !route.category && <section className="start-intro">
    <p>{t(
      'Creators and AI agents can find video tools, assets, recipes and test results here. Pick a template and work with Codex in your own folder outside the library.',
      '这里为创作者和 AI 助手整理了视频工具、素材、制作方法和实测结果。选好模板后，和 Codex 在工具库外的个人文件夹里创作。',
      '映像制作者と AI エージェントのためのツール、素材、制作手順、検証結果を探せます。テンプレートを選び、ライブラリの外にある自分のフォルダーで Codex と制作を始めましょう。')}</p>
    <div>
      <a className="start-primary" id="start-link" href={startHref(lang)} onClick={visitStart}>
        {startTitle(lang)} <ArrowRight size={17} aria-hidden/>
      </a>
      <a className="start-quiet-link" href={startHref(lang, 'folders')} onClick={visitStart}>
        <FolderTree size={16} aria-hidden/>{t('Template folders', '模板目录', 'フォルダー構成')}
      </a>
    </div>
  </section>}</>
}

type Facet = 'type' | 'cost' | 'evidence' | 'platform' | 'verdict'
function useFacets() {
  const { lang, index, t } = useShelf()
  const fields: { key: Facet; name: string; values: readonly string[]; names: string[] }[] = [
    { key: 'type', name: t('Type', '类型', '種類'), values: index.types, names: index.types.map(k => typeLabel(k, lang)) },
    { key: 'platform', name: t('Platform', '平台', '対応環境'), values: index.platforms, names: index.platforms.map(v => platformLabel(v, lang)) },
    { key: 'cost', name: t('Cost', '费用', '料金'), values: costs, names: costs.map(k => pricing[k][lang]) },
    { key: 'evidence', name: t('Evidence', '验证来源', '情報源'), values: evidence, names: evidence.map(k => proof[k][lang]) },
    { key: 'verdict', name: t('Verdict', '测试结论', '検証結果'), values: verdicts, names: verdicts.map(k => findings[k][lang]) },
  ]
  return fields
}

export function Facets() {
  const { go, t, route } = useShelf()
  const fields = useFacets()
  return <div className="facets">
    {fields.filter(field => field.values.length > 0).map(({ key, name, values, names }) =>
      <Select<string> aria-label={name} key={key} placeholder={name} value={route[key] || undefined} virtual={false}
        allowClear suffix={<ChevronDown size={14}/>} className={'facet ' + key}
        options={values.map((v, i) => ({ value: v, label: names[i] }))}
        popupMatchSelectWidth={key === 'type' || key === 'platform' ? 210 : 154}
        onChange={v => go({ [key]: v || '' })} />,
    )}
    <span className="filter-explainer">{t('These filters include directly linked local and production tests.', '来源和结论也匹配直接关联的本地实测和制片验证。', '情報源と検証結果の絞り込みには、直接関連するローカル検証と制作での検証も含まれます。')}</span>
  </div>
}

export function Toolbar({ count, onOpenFilters }: { count: number; onOpenFilters: () => void }) {
  const { index, go, route, lang, t } = useShelf()
  const facets = useFacets()
  const chips: [keyof Filters, string][] = []
  if (route.saved) chips.push(['saved', t('Bookmarks', '我的收藏', 'ブックマーク')])
  if (route.kind) chips.push(['kind', collection[route.kind][lang]])
  if (route.category) chips.push(['category', index.categories.get(route.category)?.[lang] || route.category])
  for (const field of facets) {
    const v = route[field.key]
    if (v) chips.push([field.key, field.names[field.values.indexOf(v)] || v])
  }
  return <>
    <div className="toolbar">
      <h2 aria-live="polite" aria-atomic>{route.q.trim() ? t('Results', '搜索结果', '検索結果') : t('Entries', '条目', '項目')} <strong>{count}</strong></h2>
      <div className="desktop-facets">
        <Facets />
      </div>
      <button className="mobile-filter" onClick={onOpenFilters}><SlidersHorizontal size={16}/> {t('Filters', '筛选', '絞り込み')}</button>
      <div className="views">
        {(['grid', 'list'] as const).map(v => {
          const Icon = v === 'grid' ? Grid2X2 : Rows3
          const label = v === 'grid' ? t('Cards', '卡片视图', 'カード表示') : t('List', '列表视图', 'リスト表示')
          return <button key={v} title={label} aria-label={label} aria-pressed={route.view === v}
            onClick={() => go({ view: v }, 'replace')}><Icon size={16} /></button>
        })}
      </div>
    </div>
    {chips.length > 0 && <div className="selected-filters">
      <ListFilter size={16} />
      {chips.map(([key, label]) =>
        <button className="chip" key={key} aria-label={t('Remove filter ', '取消筛选 ', '絞り込みを解除 ') + label}
          onClick={() => go({ [key]: filters[key] })}>{label}<X size={13} /></button>,
      )}
      <button className="clear" onClick={() => go({ ...filters, q: route.q })}>{t('Clear filters', '清除筛选', '絞り込みを解除')}</button>
      {route.evidence === 'local' || route.evidence === 'production' || route.verdict
        ? <span>{t('Includes linked tests', '含直接关联的实测', '直接関連する検証を含む')}</span> : null}
    </div>}
  </>
}
