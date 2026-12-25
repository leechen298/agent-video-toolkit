import { useLayoutEffect, useRef, useState } from 'react'
import type { KeyboardEvent, ReactNode } from 'react'
import { ChevronDown, ChevronRight, FileText, Folder, FolderOpen } from 'lucide-react'
import { folderNote, makeFolders, shotPath, unitLabel } from './startFolders.ts'
import type { FolderNode } from './startFolders.ts'
import { useShelf } from './ui.tsx'

declare const __AVT_SERIES_FILES__: string[]
const entries = makeFolders(__AVT_SERIES_FILES__)
const spine = shotPath.split('/').map((_, i, parts) => parts.slice(0, i + 1).join('/'))

export function TemplateTree({ download }: { download: ReactNode }) {
  const { lang, t } = useShelf()
  const [expanded, setExpanded] = useState(() => new Set(spine))
  const [selection, select] = useState(shotPath)
  const tree = useRef<HTMLDivElement>(null)
  // Only scroll this panel. A short screen can otherwise stop one row above
  // the selected shot while the button says the shot is already in view.
  useLayoutEffect(() => {
    const panel = tree.current
    if (!panel || selection !== shotPath || !expanded.has(shotPath)) return
    const row = panel.querySelector<HTMLButtonElement>('button[aria-current="true"]')
    if (!row) return
    const offset = row.getBoundingClientRect().bottom - panel.getBoundingClientRect().top + panel.scrollTop
    panel.scrollTop = Math.max(0, offset + 2 * row.offsetHeight - panel.clientHeight + 3)
  }, [expanded, selection])
  function toggle(node: FolderNode) {
    select(node.path)
    if (!node.children.length) return
    const next = new Set(expanded)
    if (next.has(node.path)) next.delete(node.path)
    else next.add(node.path)
    setExpanded(next)
  }

  // Each disclosure also works with Tab and Enter. Arrow keys are shortcuts.
  function navigate(e: KeyboardEvent<HTMLButtonElement>, node: FolderNode, open: boolean) {
    const buttons = Array.from(tree.current!.querySelectorAll<HTMLButtonElement>('button[data-path]'))
    const index = buttons.indexOf(e.currentTarget)
    if (e.key === 'ArrowUp') buttons[index - 1]?.focus()
    else if (e.key === 'ArrowDown') buttons[index + 1]?.focus()
    else if (e.key === 'Home') buttons[0].focus()
    else if (e.key === 'End') buttons[buttons.length - 1].focus()
    else if (e.key === 'ArrowRight' && node.children.length) {
      if (open) buttons[index + 1]?.focus()
      else toggle(node)
    } else if (e.key === 'ArrowLeft') {
      if (open) toggle(node)
      else buttons.find(b => b.dataset.path === node.path.split('/').slice(0, -1).join('/'))?.focus()
    } else return
    e.preventDefault()
  }

  function branch(nodes: FolderNode[]): ReactNode {
    return <ul>{nodes.map(node => {
      const expandable = !!node.children.length
      const open = expandable && expanded.has(node.path)
      const Icon = node.directory ? (open ? FolderOpen : Folder) : FileText
      const label = unitLabel(lang, node.name)
      return <li key={node.path}>
        <button type="button" data-path={node.path} aria-current={node.path === selection ? 'true' : undefined}
          aria-expanded={expandable ? open : undefined} onClick={() => toggle(node)} onKeyDown={e => navigate(e, node, open)}>
          {expandable ? (open ? <ChevronDown size={14} aria-hidden/> : <ChevronRight size={14} aria-hidden/>) : <i/>}
          <Icon size={16} aria-hidden/>
          <span>{node.name}{node.directory ? '/' : ''}</span>
          {label && <small>{label}</small>}
        </button>
        {open && branch(node.children)}
      </li>
    })}</ul>
  }

  return <section className="start-panel">
    <div className="start-heading">
      <h2>{t('Inside the blank series project', '多集空白工程里有什么？', '空のシリーズプロジェクトの中身')}</h2>
      {download}
    </div>
    <p>{t(
      'Explore the actual files in series-project.zip. Choose a folder to see what belongs there. Empty folders are shown without their .gitkeep placeholders.',
      '这里展示 series-project.zip 里的实际文件。点文件夹可以查看用途。空目录保留，隐藏了占位用的 .gitkeep。',
      'series-project.zip に入っている実際のファイルです。フォルダーを選ぶと使い方が表示されます。空のフォルダーも表示し、.gitkeep は省いています。')}</p>
    <div className="start-explorer">
      <div className="start-folders" ref={tree}>
        <div className="start-folder-head">
          <strong>series-project/</strong>
          <button type="button" onClick={() => {
            setExpanded(new Set(spine))
            select(shotPath)
          }}>{t('Show first shot', '定位首镜', '最初のカットへ')}</button>
        </div>
        {branch(entries)}
      </div>
      <aside>
        <div className="start-purpose" aria-live="polite" aria-atomic="true">
          <code className="start-path">{selection}</code>
          <p>{folderNote(lang, selection)}</p>
        </div>
        <div className="start-retain">
          <h3>{t('What you add later', '以后会补入哪些内容', '制作中に加えるもの')}</h3>
          <p>{t(
            'The ZIP starts with one planned shot. Save your method and settings under Processing/v001/Build/. After approval keep the effective method, locked asset and tool lists, review record and output together in Finished/.',
            'ZIP 里有一个待制作的镜头。做法和参数写在 Processing/v001/Build/。定稿时，把生效的方法、素材和工具锁定清单、验收记录与镜头成片一起放到 Finished/。',
            'ZIP には計画段階のカットが一つあります。手順と設定は Processing/v001/Build/ に記録します。確定時は採用した手順、素材とツールの固定リスト、承認記録、出力を Finished/ に残します。')}</p>
          <p>{t(
            'Keep originals in Materials/. Assemble the episode in Editing/ and export it to Delivery/. Back up your sources and test a rebuild before considering cleanup.',
            '原件保存在 Materials/。整集在 Editing/ 剪辑，导出到 Delivery/。考虑清理前先备份原件并验证重建。',
            '原本は Materials/ に保管し、話全体を Editing/ で編集して Delivery/ に出力します。整理の前にバックアップを取り、再構築を試します。')}</p>
        </div>
      </aside>
    </div>
  </section>
}
