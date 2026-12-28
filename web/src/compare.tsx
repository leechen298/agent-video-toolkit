import { useRef, useState } from 'react'
import type { ReactNode } from 'react'
import Modal from 'antd/es/modal'
import { ArrowUpRight, ChevronLeft, ChevronRight, Columns2, X } from 'lucide-react'
import {
  compareRows, compareTests, comparisonLimit, entryURL, needsRightsReview, reviewURL, scopeSection, verdicts,
} from './library.ts'
import type { RecordItem, Row } from './library.ts'
import { findings, licenseLabel, linkLabel, platformLabel, pricing, proof, typeLabel } from './labels.ts'
import { Proof, ResourceLink, useShelf } from './ui.tsx'

function TestFinding({ test }: { test: RecordItem }) {
  const { index, lang } = useShelf()
  const scope = scopeSection(test)
  return <div className="finding">
    <Proof row={index.byId.get(test.id)!} direct />
    <ResourceLink id={test.id}>{test.title[lang]} <ArrowUpRight size={13}/></ResourceLink>
    <p>{test.summary[lang]}</p>
    {scope && <p><strong>{scope.heading[lang]}</strong> {scope.body[lang]}</p>}
  </div>
}

function TestEvidence({ row }: { row: Row }) {
  const { t, lang } = useShelf()
  const tests = compareTests(row)
  const [first, ...others] = tests
  if (!first) return <span className="quiet">{t('No linked tests', '暂无关联实测', '関連する検証なし')}</span>
  return <>
    {!!others.length && <div className="verdict-counts">
      {verdicts.map(verdict => {
        const count = tests.filter(test => test.verdict === verdict).length
        return count ? <span key={verdict} className={'proof ' + verdict}>{findings[verdict][lang]} {count}</span> : null
      })}
    </div>}
    <TestFinding test={first} />
    {!!others.length && <details>
      <summary>{t('More reports (' + others.length + ')', '其余 ' + others.length + ' 份报告', 'その他のレポート（' + others.length + '件）')}</summary>
      {others.map(test => <TestFinding key={test.id} test={test} />)}
    </details>}
  </>
}

function Origin({ row }: { row: Row }) {
  const { t, lang } = useShelf()
  const { item } = row
  const first = item.links[0]
  const offline = location.protocol === 'file:'
  const source = entryURL(item.entry, offline)
  const launch = reviewURL(item, lang)
  return <>
    <span className="quiet">{typeLabel(item.type, lang)} · {proof[item.evidence][lang]}</span>
    {first && <a href={first.url} target="_blank" rel="noreferrer noopener">{linkLabel(first.label, lang)} <ArrowUpRight size={13}/></a>}
    {launch && <a href={launch} target="_blank" rel="noreferrer noopener">{t('Open reviewer', '打开审片工具', 'レビュー画面を開く')} <ArrowUpRight size={13}/></a>}
    {source && !(offline && launch) && <a href={source} target="_blank" rel="noreferrer noopener">
      {offline ? t('Local file', '本地文件', 'ローカルファイル') : t('Repository file', '仓库文件', 'リポジトリのファイル')} <ArrowUpRight size={13}/>
    </a>}
  </>
}

function ComparisonTable({ rows }: { rows: Row[] }) {
  const { t, lang } = useShelf()
  const scroller = useRef<HTMLDivElement>(null)
  const move = (direction: number) => {
    const box = scroller.current
    if (box) box.scrollBy({ left: direction * box.clientWidth / 2 })
  }
  const missing = <span className="quiet">{t('Not listed', '未列明', '記載なし')}</span>
  const tableRow = (field: string, draw: (row: Row) => ReactNode) => <tbody>
    <tr><th scope="rowgroup" colSpan={rows.length}><span>{field}</span></th></tr>
    <tr>{rows.map(row => <td key={row.item.id}>{draw(row)}</td>)}</tr>
  </tbody>
  return <>
    {rows.length > 2 && <div className="compare-pan">
      <span>{t('Swipe for more', '横向滑动查看更多', '横にスワイプして表示')}</span>
      <button onClick={() => move(-1)} aria-label={t('One column left', '向左一列', '左へ1列')}><ChevronLeft size={18}/></button>
      <button onClick={() => move(1)} aria-label={t('One column right', '向右一列', '右へ1列')}><ChevronRight size={18}/></button>
    </div>}
    <div className="compare-scroll" ref={scroller} tabIndex={0} role="region" aria-label={t('Comparison results', '对比结果', '比較結果')}>
      <table className={'cols-' + rows.length} aria-label={t('Entry comparison', '条目对比', '項目の比較')}>
        <thead><tr>{rows.map(({ item }) => <th key={item.id} scope="col">
          <ResourceLink id={item.id}>{item.title[lang]} <ArrowUpRight size={14}/></ResourceLink>
          {item.version && <small>{item.version}</small>}
        </th>)}</tr></thead>
        {tableRow(t('Source', '资料来源', '出典'), row => <Origin row={row}/>)}
        {tableRow(t('Cost and license', '费用与许可', '料金とライセンス'), row => <>
          {needsRightsReview(row.item) && <Proof row={row} direct/>}
          {row.item.cost && <strong>{pricing[row.item.cost][lang]} </strong>}
          {row.item.license ? licenseLabel(row.item.license, lang) : missing}
        </>)}
        {tableRow(t('Platforms', '平台', '対応環境'), ({ item }) => item.platforms?.map(p => platformLabel(p, lang)).join(' · ') || missing)}
        {tableRow(t('Use and limitations', '用途与限制', '用途と制約'), ({ item }) => {
          const scope = scopeSection(item)
          return <>{item.summary[lang]}{scope && item.kind !== 'benchmark' && <p>{scope.body[lang]}</p>}</>
        })}
        {tableRow(t('Test results and scope', '实测结果与范围', '検証結果と範囲'), row => <TestEvidence row={row}/>)}
      </table>
    </div>
  </>
}

export function Comparison() {
  const { index, saved, route } = useShelf()
  const rows = compareRows(index, saved, [...saved])
  if (!rows.length || route.detail) return null
  return <ComparisonDock rows={rows}/>
}

function ComparisonDock({ rows }: { rows: Row[] }) {
  const { t, lang, save, clearComparison } = useShelf()
  const [open, setOpen] = useState(false)
  const title = t('Compare entries', '并排对比', '項目を比較')
  return <>
    <section className="compare-dock" aria-label={title}>
      <strong role="status"><Columns2 size={18}/>{rows.length} / {comparisonLimit}</strong>
      <div className="compare-picks">
        {rows.map(({ item }) => {
          const label = t('Remove ', '移出对比 · ', '比較から外す · ') + item.title[lang]
          return <button key={item.id} title={label} aria-label={label} onClick={() => save(item.id)}>
            <span>{item.title[lang]}</span><X size={15}/>
          </button>
        })}
      </div>
      <button className="compare-clear" onClick={clearComparison}>
        {t('Clear', '清空对比', '比較を解除')}
      </button>
      <button className="compare-open" disabled={rows.length < 2} onClick={() => setOpen(true)}>
        {rows.length < 2 ? t('Pick one more', '再选一项', 'あと1件選択') : t('Compare', '开始对比', '比較する')}
      </button>
    </section>
    <Modal open={open} onCancel={() => setOpen(false)} title={title} centered destroyOnHidden
      closable={{ 'aria-label': t('Close', '关闭', '閉じる') }} footer={null} width={rows.length === 2 ? 820 : 1160}
      styles={{ container: { paddingInline: 'clamp(10px, 2vw, 24px)' }, body: { maxHeight: '72vh', overflowY: 'auto' } }}>
      <div className="comparison"><ComparisonTable rows={rows}/></div>
    </Modal>
  </>
}
