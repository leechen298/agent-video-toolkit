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
      <h2>{t('Inside the blank project', '空白工程里有什么？', '空のプロジェクトの中身')}</h2>
      {download}
    </div>
    <p>{t(
      'Explore the actual files in video-project.zip. Choose a folder to see what belongs there. Empty folders are shown without their .gitkeep placeholders.',
      '这里展示 video-project.zip 里的实际文件。点文件夹可以查看用途。空目录保留，隐藏了占位用的 .gitkeep。',
      'video-project.zip に入っている実際のファイルです。フォルダーを選ぶと使い方が表示されます。空のフォルダーも表示し、.gitkeep は省いています。')}</p>
    <div className="start-explorer">
      <div className="start-folders" ref={tree}>
        <div className="start-folder-head">
          <strong>video-project/</strong>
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
          <h3>{t('Adapt the folders to your story', '按创作需要整理文件', '作品に合わせて整理する')}</h3>
          <p>{t(
            'The template starts with one episode and one shot. Tell Codex what happens next. It can add shots and episodes, adjust the folders or keep an existing structure.',
            '模板从一集一镜开始。告诉 Codex 后续剧情，它可以按需加镜头、加集，调整目录，也可以沿用已有工程的结构。',
            'テンプレートは第 1 話の最初の 1 カットから始まります。物語の続きを伝えれば、Codex がカットや話を追加し、既存の構成を活かしながらフォルダーを調整できます。')}</p>
          <p>{t(
            'For example, Codex can keep originals in Materials/, drafts in Processing/ and exports in Delivery/. Keep a separate backup before cleanup.',
            '例如，Codex 可以把原件放在 Materials/、草稿放在 Processing/、成片放在 Delivery/。清理前请另做备份。',
            '例えば Codex は原本を Materials/、作業中の版を Processing/、完成映像を Delivery/ に整理できます。削除の前に別途バックアップを取ってください。')}</p>
        </div>
      </aside>
    </div>
  </section>
}
