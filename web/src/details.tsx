import { useLayoutEffect, useRef } from 'react'
import Drawer from 'antd/es/drawer'
import Button from 'antd/es/button'
import { ArrowUpRight, BookOpen, Check, ChevronDown, ChevronLeft, ChevronRight, Download, Link2, Terminal, X } from 'lucide-react'
import { entryURL, hashFor, initial, isMeasured, needsRightsReview, reviewURL, visibleTags } from './library.ts'
import { startHref, startTitle } from './start.ts'
import { manualForItem } from './manuals.ts'
import { Topic } from './topic.tsx'
import type { RecordItem, Row } from './library.ts'
import { collection, licenseLabel, linkLabel, platformLabel, pricing, proof, typeLabel } from './labels.ts'
import { CompareButton, CopyButton, LanguagePicker, Proof, ResourceLink, Tile, useShelf } from './ui.tsx'

function Snippet({ text }: { text: string }) {
  const { t } = useShelf()
  return <div className="snippet">
    <div className="snippet-head"><Terminal size={16} /><CopyButton value={text} label={t('Copy', '复制', 'コピー')} /></div>
    <pre><code>{text}</code></pre>
  </div>
}

function Relations({ title, items }: { title: string; items: RecordItem[] }) {
  const { lang, index } = useShelf()
  if (!items.length) return null
  return <section className="relations">
    <h3>{title} <span>{items.length}</span></h3>
    {items.map(item => <ResourceLink className="relation" key={item.id} id={item.id}>
      <Tile item={item} />
      <div>
        <span className="relation-label">{collection[item.kind][lang]} <Proof row={index.byId.get(item.id)!} direct /></span>
        <strong>{item.title[lang]}</strong>
        <small>{item.summary[lang]}</small>
      </div>
      <ChevronRight size={16} />
    </ResourceLink>)}
  </section>
}

function Chapters({ item }: { item: RecordItem }) {
  const { index: { guides }, lang, t } = useShelf()
  const position = guides.findIndex(x => x.id === item.id)
  const previous = guides[position - 1]
  const next = guides[position + 1]
  return <nav className="chapters" aria-label={t('Guide chapters', '制片指南目录', '制作ガイドの目次')}>
    <div>
      {previous && <ResourceLink id={previous.id} title={previous.title[lang]} rel="prev">
        <ChevronLeft size={15} />{t('Previous', '上一篇', '前の章')}
      </ResourceLink>}
      {next && <ResourceLink id={next.id} title={next.title[lang]} rel="next">
        {t('Next', '下一篇', '次の章')}<ChevronRight size={15} />
      </ResourceLink>}
    </div>
    <details key={item.id}>
      <summary>{t('Chapters', '目录', '目次')} {position + 1} / {guides.length}<ChevronDown size={14}/></summary>
      {guides.map(g => g.id === item.id
        ? <span aria-current="page" key={g.id}>{g.title[lang]}</span>
        : <ResourceLink key={g.id} id={g.id}>{g.title[lang]}</ResourceLink>)}
    </details>
  </nav>
}

function RecordDetails({ row }: { row: Row }) {
  const { lang, index, t, visitStart } = useShelf()
  const { item, reports, relations } = row
  const {
    id, title, summary, kind, type, categories, tags, evidence, links, license, cost,
    platforms, version, date, thumbnail, download, entry, command, sections,
  } = item
  const offline = location.protocol === 'file:'
  const launch = reviewURL(item, lang)
  const manual = manualForItem(item)
  const source = entryURL(entry, offline)
  const sourceLabel = entry?.startsWith('examples/') ? t('Example file', '示例文件', 'サンプル')
    : entry?.endsWith('.csv') ? t('Data table', '数据表', 'データ表')
    : entry?.endsWith('.md') ? t('Source file', '源文件', 'ソースファイル')
    : offline ? t('Local source', '本地源码', 'ローカルのソース') : t('View source', '仓库源码', 'ソースを見る')
  const [first, ...others] = links
  const meta = [
    [t('Type', '类型', '種類'), typeLabel(type, lang)], [t('Evidence', '依据', '根拠'), proof[evidence][lang]],
    [t('Cost', '费用', '料金'), cost ? pricing[cost][lang] : null], [t('Version', '版本', 'バージョン'), version],
    [t('Date', '日期', '日付'), date], [t('Platforms', '平台', '対応環境'), platforms?.map(p => platformLabel(p, lang)).join(' · ')],
    [t('License', '许可', 'ライセンス'), license && licenseLabel(license, lang)],
  ].filter(([, value]) => value)
  const related = relations.filter(x => !isMeasured(x))
  const heading = useRef<HTMLHeadingElement>(null)
  useLayoutEffect(() => {
    // Links inside an open drawer should start the next report at its own heading.
    const parent = heading.current?.closest('.ant-drawer-body')
    if (parent) parent.scrollTop = 0
    heading.current?.focus({ preventScroll: true })
  }, [id])
  return <div className="record">
    <div className="record-top">
      {!thumbnail && <Tile item={item} />}
      <span>{collection[kind][lang]}</span>
      <Proof row={row} direct />
    </div>
    <h2 ref={heading} tabIndex={-1}>{title[lang]}</h2>
    {kind === 'guide' && <Chapters item={item}/>}
    <p className="intro">{summary[lang]}</p>
    {!reports.length && !isMeasured(item) && <p className="no-tests">{t('No local or production tests are linked to this entry.', '暂无关联的本地实测或制片验证。', '関連するローカル検証や制作での検証は登録されていません。')}</p>}
    {needsRightsReview(item) && <p className="rights-note">
      {t('Reference only. Check terms for your use before proceeding. Do not automate downloads or pass this material to a generator.', '只作查阅。请先核对具体用途的许可条件，勿自动下载或交给生成工具。', '参照専用です。利用目的に合うライセンスか事前に確認してください。自動ダウンロードや生成ツールへの入力は避けてください。')}
    </p>}
    <div className="record-actions">
      {launch && <Button type="primary" href={launch} target="_blank" rel="noreferrer noopener">
        {t('Open reviewer', '打开审片工具', 'レビュー画面を開く')} <ArrowUpRight size={15}/>
      </Button>}
      {first && <Button type="primary" href={first.url} target="_blank" rel="noreferrer noopener">
        {linkLabel(first.label, lang)} <ArrowUpRight size={15} />
      </Button>}
      {id === 'series-project' && <a className="project-guide-link" href={startHref(lang, 'ready')} onClick={visitStart}>
        <BookOpen size={15} aria-hidden/>{startTitle(lang)}
      </a>}
      {id === 'series-project' && <Button type="primary" href="./downloads/series-project.zip" download="series-project.zip">
        <Download size={15} aria-hidden/>{t('Download blank series ZIP', '下载多集空白工程 ZIP', '空のシリーズ ZIP をダウンロード')}
      </Button>}
      {source && !(offline && launch) && <Button href={source} target="_blank" rel="noreferrer noopener" type={first || launch || manual ? 'default' : 'primary'}>
        {sourceLabel} <ArrowUpRight size={15} />
      </Button>}
      {!!reports.length && <Button onClick={() => document.getElementById('reports')?.scrollIntoView({ block: 'start' })}>
        {t('Test reports', '查看实测', '検証レポート')} · {reports.length}
      </Button>}
    </div>
    {manual && <Topic key={id} id={manual} label={kind === 'tool' ? t('How to use', '使用说明', '使い方') : undefined}/>}
    {thumbnail && <div className="preview"><img src={'./' + thumbnail} alt={title[lang]} /></div>}
    <dl className="meta">
      {meta.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}
    </dl>
    <div className="taxonomy">
      {categories.map(c => <span className="tag" key={c}>{index.categories.get(c)?.[lang]}</span>)}
    </div>
    {sections.map(({ heading, body, code }, i) =>
      <section className="section" key={i}>
        <h3>{heading[lang]}</h3>
        <p>{body[lang]}</p>
        {code && <Snippet text={code} />}
      </section>,
    )}
    {command && <section className="section">
      <h3>{t('Example command', '调用示例', 'コマンド例')}</h3><Snippet text={command} />
    </section>}
    {entry && <section className="section">
      <h3>{t('Repository path', '仓库路径', 'リポジトリ内のパス')}</h3>
      <div className="copy-line"><code>{entry}</code><CopyButton label={t('Copy path', '复制路径', 'パスをコピー')} value={entry} /></div>
    </section>}
    {download && <section className="section">
      <h3>{t('Pinned download', '固定版本文件', '指定バージョンのファイル')}</h3>
      <a className="download" href={download.url} target="_blank" rel="noreferrer noopener">
        <Download size={17} />{t('Get from source', '从来源获取', '配布元から取得')} · {download.bytes.toLocaleString(lang)} {t('bytes', '字节', 'バイト')}<ArrowUpRight size={16} />
      </a>
      <div className="copy-line"><code>SHA-256<br/>{download.sha256}</code><CopyButton value={download.sha256} label={t('Copy hash', '复制摘要', 'ハッシュをコピー')} /></div>
    </section>}
    {!!others.length && <section className="section">
      <h3>{t('Additional sources', '更多来源', 'その他の出典')}</h3>
      {others.map((link, i) => <a key={i} className="more-link" href={link.url} target="_blank" rel="noreferrer noopener">
        <Link2 size={15} />{linkLabel(link.label, lang)}<ArrowUpRight size={16} />
      </a>)}
    </section>}
    <div id="reports"><Relations title={t('Linked tests', '关联实测', '関連する検証')} items={reports} /></div>
    <Relations title={t('Related entries', '相关条目', '関連項目')} items={related} />
    <section className="section">
      <h3>{t('Agent lookup', 'Agent 查询', 'エージェントで検索')}</h3>
      <p>{t('Read this record as JSON from the repository root.', '在仓库根目录查看这份记录的 JSON。', 'リポジトリのルートでこの項目の JSON を表示します。')}</p>
      <Snippet text={'python3 avt show ' + id + ' --json'} />
      <div className="keywords">{visibleTags(tags, lang).map((tag, i) => <span key={i}>#{tag}</span>)}</div>
    </section>
  </div>
}

export function Details({ close }: { close: () => void }) {
  const { index, route, lang, t } = useShelf()
  const row = index.byId.get(route.detail)
  const local = location.protocol === 'file:'
  const target = hashFor({ ...initial, lang, detail: row?.item.id || '' })
  const link = local ? 'docs/index.html' + target : new URL(target, location.href).href
  return <Drawer className="reader" size="min(100vw, 638px)" open={!!route.detail}
    onClose={close} closable={{ 'aria-label': t('Close', '关闭', '閉じる') }} closeIcon={<X size={20}/>} destroyOnHidden
    title={row ? <span className="record-id">{row.item.id}</span> : t('Entry details', '条目详情', '項目の詳細')}
    extra={<div className="reader-tools">
      <LanguagePicker />
      {row && <><CopyButton label={local ? t('Copy relative path', '复制相对路径', '相対パスをコピー') : t('Copy link', '复制链接', 'リンクをコピー')} value={link} />
      <CompareButton item={row.item} /></>}
    </div>}>
    {row ? <RecordDetails row={row} /> :
      <div className="not-found"><h2>{t('Entry not found', '没有找到该条目', '項目が見つかりません')}</h2>
        <p>{t('This link may be outdated. Search the library to continue.', '链接可能已过期。请返回目录查找。', '古いリンクの可能性があります。一覧に戻って検索してください。')}</p>
        <Button icon={<Check size={16} />} onClick={close}>{t('Back to library', '返回目录', '一覧に戻る')}</Button>
      </div>}
  </Drawer>
}
