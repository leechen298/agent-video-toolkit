import type { Step } from './start.ts'
import type { Localized, Locale, RecordItem } from './library.ts'

export const groups = {
  production: { en: 'Getting started', zh: '开始制作', ja: 'はじめに' },
  tools: { en: 'Tool manuals', zh: '工具手册', ja: 'ツールの手引き' },
  contributing: { en: 'For contributors', zh: '参与维护', ja: '開発と参加' },
} as const

export type Manual = { id: string; group: keyof typeof groups; title: Localized; source: Localized }

const def = (group: Manual['group'], id: string, base: string, en: string, zh: string, ja: string): Manual => ({
  id, group, title: { en, zh, ja },
  source: { en: base + '.md', zh: base + '.zh-CN.md', ja: base + '.ja.md' },
})

export const manuals: Manual[] = [
  def('production', 'production', 'production-guide/README', 'Plan a short sequence', '用两镜练习制片', '2 ショットで学ぶ映像制作'),
  def('production', 'first-animation', 'templates/video-project/START-HERE', 'Your first animation', '从零制作第一段动画', '初めてのアニメ制作'),
  def('production', 'project-starter', 'guides/project-starter', 'Create a project', '创建工程', 'プロジェクトを作る'),
  def('production', 'series-project', 'templates/video-project/README', 'Organizing your project files', '工程文件整理建议', 'プロジェクトファイルの整理のヒント'),
  def('production', 'series-format', 'templates/video-project/FORMAT', 'Shot and release files', '镜头清单与定稿恢复', 'カットの管理と復元'),
  def('production', 'agents', 'guides/agents', 'Agent usage guide', 'Agent 使用说明', 'エージェント向け利用ガイド'),
  def('production', 'cli', 'guides/cli', 'Search from the CLI', '命令行检索', 'コマンドライン検索'),
  def('tools', 'asset-ledger', 'tools/asset-ledger/README', 'Asset ledger', '素材台账', '素材台帳'),
  def('tools', 'gltf-inspector', 'tools/gltf-inspector/README', 'glTF inspector', 'glTF 模型检查', 'glTF 検査'),
  def('tools', 'render-queue', 'tools/render-queue/README', 'Render queue', '渲染队列', 'レンダーキュー'),
  def('tools', 'model-audition', 'tools/model-audition/README', 'Model audition', '三维模型试镜', 'モデルのテスト撮影'),
  def('tools', 'frame-compare', 'tools/frame-compare/README', 'Frame comparison', '同帧画面对照', '同一フレームの比較'),
  def('tools', 'motion-compare', 'tools/motion-compare/README', 'Motion comparison', '原速视频对照', '等速の映像比較'),
  def('tools', 'cut-trace', 'tools/cut-trace/README', 'Trace review notes', '审片意见追溯与返修索引', '指摘の追跡と修正索引'),
  def('tools', 'contact-check', 'tools/contact-check/README', 'Occlusion and contact', '遮挡与接触检查', '遮蔽と接触の検査'),
  def('tools', 'motion-trace', 'tools/motion-trace/README', 'Screen motion', '画面轨迹与折返', '画面上の軌跡と反転'),
  def('tools', 'cloud-continuity', 'tools/cloud-continuity/README', 'Cloud continuity', '云层连续性', '雲の連続性'),
  def('tools', 'pilot-plan', 'tools/pilot-plan/README', 'Render from approved frames', '试拍复用与补拍', '試写の再利用と追加レンダー'),
  def('tools', 'packet-guard', 'tools/packet-guard/README', 'Protected packets', '局部换画的保护区', '差し替え範囲外のパケット'),
  def('tools', 'exr-check', 'tools/exr-check/README', 'EXR check', 'EXR 图层检查', 'EXR チャンネル検査'),
  def('tools', 'media-packager', 'tools/media-packager/README', 'Media packager', '多语封装', '多言語パッケージ化'),
  def('tools', 'video-qc', 'tools/video-qc/README', 'Video QC', '视频质检', '映像の品質検査'),
  def('tools', 'video-review', 'tools/video-review/README', 'Frame review', '逐帧审片', '映像レビュー'),
  def('tools', 'test-report', 'guides/test-report', 'Reproduction reports', '生成实测报告', 'テスト報告の生成'),
  def('contributing', 'contribute', 'CONTRIBUTING', 'Contribute', '贡献指南', '参加方法'),
  def('contributing', 'architecture', 'guides/architecture', 'Catalog format', '资料格式', 'カタログの仕様'),
  def('contributing', 'adapters', 'guides/adapters', 'Portable tools', '工具接入', 'ツールの接続'),
  def('contributing', 'languages', 'guides/languages', 'Language review', '语言复核', '翻訳の確認'),
  def('contributing', 'implementation', 'guides/implementation', 'Acceptance checks', '验收清单', '検証項目'),
  def('contributing', 'web', 'web/README', 'Website', '前端工程', 'ウェブ開発'),
]

export const startTopics: Record<Step, string[]> = {
  ready: ['first-animation'],
  project: ['project-starter', 'series-project'],
  preview: ['series-format'],
  folders: ['series-project'],
}

export const developerTopics = manuals.filter(m => m.id === 'agents' || m.id === 'cli' || m.group === 'contributing')

// Older, shareable links still work without JavaScript.
export function manualHref(lang: Locale, id = 'production') {
  if (!['en','zh','ja'].includes(lang) || !manuals.some(m => m.id === id)) {
    throw Error('Unknown manual or locale')
  }
  return './manuals/' + lang + '.html#' + id
}

type Subject = Pick<RecordItem, 'id' | 'kind'> & Partial<Pick<RecordItem, 'related'>>

export function manualForItem({id, kind, related}: Subject) {
  if (kind === 'guide') return 'production'
  if (kind === 'recipe' && id === 'project-starter') return 'project-starter'
  if (kind === 'recipe' && id === 'series-project') return 'series-project'
  if (kind === 'benchmark' && id === 'series-recovery') return 'series-format'
  const hasToolManual = (key: string) => manuals.some(m => m.group === 'tools' && m.id === key)
  if (kind === 'recipe') return related?.find(hasToolManual)
  return kind === 'tool' && hasToolManual(id) ? id : undefined
}
