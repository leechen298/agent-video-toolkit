import type { Cost, Evidence, Kind, Locale, Localized, Verdict } from './library.ts'

export const languages = [
  { value: 'en', html: 'en', label: 'English', short: 'EN' },
  { value: 'zh', html: 'zh-CN', label: '简体中文', short: '中文' },
  { value: 'ja', html: 'ja', label: '日本語', short: 'JA' },
] as const

export function say(lang: Locale) {
  return (en: string, zh: string, ja: string) => ({ en, zh, ja })[lang]
}

export const startLabel = { en: 'Start creating', zh: '开始制作', ja: '制作を始める' }
export const developerLabel = { en: 'Developer docs', zh: '开发者文档', ja: '開発者向け資料' }

export const collection: Record<Kind, Localized> = {
  catalog: { en: 'Resources', zh: '第三方资源', ja: '外部リソース' },
  tool: { en: 'Toolkit', zh: '自研工具', ja: '独自ツール' },
  recipe: { en: 'Recipes', zh: '制作方案', ja: '制作レシピ' },
  benchmark: { en: 'Benchmarks', zh: '测评报告', ja: '検証レポート' },
  showcase: { en: 'Showcases', zh: '案例拆解', ja: '事例解説' },
  guide: { en: 'Production guide', zh: '制片指南', ja: '制作ガイド' },
}
export const proof: Record<Evidence, Localized> = {
  research: { en: 'Research', zh: '资料调研', ja: '資料調査' },
  official: { en: 'Official demo', zh: '官方示例', ja: '公式デモ' },
  community: { en: 'Community', zh: '社区实践', ja: '利用者の事例' },
  local: { en: 'Local test', zh: '本地实测', ja: 'ローカル検証' },
  production: { en: 'Production test', zh: '制片验证', ja: '制作での検証' },
}
export const findings: Record<Verdict, Localized> = {
  pass: { en: 'Passed', zh: '通过', ja: '合格' },
  conditional: { en: 'Conditional', zh: '有条件', ja: '条件付き' },
  fail: { en: 'Failed', zh: '未通过', ja: '不合格' },
  inconclusive: { en: 'Inconclusive', zh: '待复核', ja: '判定保留' },
}
export const pricing: Record<Cost, Localized> = {
  free: { en: 'Free', zh: '免费', ja: '無料' },
  mixed: { en: 'Mixed', zh: '部分免费', ja: '一部無料' },
  paid: { en: 'Paid', zh: '付费', ja: '有料' },
  unknown: { en: 'Unknown', zh: '待确认', ja: '要確認' },
}

// These strings originate in shared machine-readable fields. Keep the
// canonical values for filters and exports and translate only for display.
type Names = Record<string, { zh: string, ja: string }>
const names = (terms: Names, value: string, lang: Locale) =>
  lang === 'en' || !Object.hasOwn(terms, value) ? value : terms[value][lang]

const types: Names = {
  software: { zh: '软件', ja: 'ソフトウェア' },
  model: { zh: '三维模型', ja: '3Dモデル' },
  texture: { zh: '贴图', ja: 'テクスチャ' },
  tool: { zh: '工具', ja: 'ツール' },
  asset: { zh: '素材', ja: '素材' },
  'asset-library': { zh: '素材库', ja: '素材ライブラリ' },
  'ai-model': { zh: 'AI 模型', ja: 'AIモデル' },
  dataset: { zh: '数据集', ja: 'データセット' },
  library: { zh: '程序库', ja: 'コードライブラリ' },
  plugin: { zh: '插件', ja: 'プラグイン' },
  service: { zh: '服务', ja: 'サービス' },
  'model-import': { zh: '模型导入', ja: 'モデル読込' },
  guide: { zh: '指南', ja: 'ガイド' },
  method: { zh: '方法', ja: '手法' },
  workflow: { zh: '流程', ja: 'ワークフロー' },
  script: { zh: '脚本', ja: 'スクリプト' },
  example: { zh: '示例', ja: 'サンプル' },
  technique: { zh: '技法', ja: '技法' },
  pipeline: { zh: '工程', ja: '制作工程' },
  'case-study': { zh: '案例', ja: '事例研究' },
  cli: { zh: '命令行', ja: 'コマンドライン' },
  test: { zh: '测试', ja: 'テスト' },
  'quality-control': { zh: '质量检测', ja: '品質管理' },
  material: { zh: '材质', ja: 'マテリアル' },
  data: { zh: '数据', ja: 'データ' },
  collection: { zh: '素材合集', ja: '素材集' },
  'compatibility-test': { zh: '兼容性测试', ja: '互換性テスト' },
  'model-inspection': { zh: '模型检查', ja: 'モデル検査' },
  'model-fit': { zh: '模型适配', ja: 'モデル適合性' },
  interchange: { zh: '格式交换', ja: 'データ交換' },
  'render-test': { zh: '渲染测试', ja: 'レンダリング検証' },
  'mapping-test': { zh: '帧映射测试', ja: 'フレーム対応の検証' },
  'video-test': { zh: '视频测试', ja: '動画検証' },
  'interface-test': { zh: '界面测试', ja: '操作画面の検証' },
  'format-test': { zh: '格式测试', ja: '形式検証' },
  'delivery-workflow': { zh: '交付流程', ja: '納品手順' },
  'media-inspection': { zh: '媒体核验', ja: 'メディア検査' },
  'media-packaging': { zh: '媒体封装', ja: 'メディア多重化' },
  'round-trip-test': { zh: '往返测试', ja: '往復テスト' },
  hdri: { zh: '环境光贴图', ja: 'HDRI環境マップ' },
  documentation: { zh: '技术文档', ja: '技術資料' },
  'asset-management': { zh: '资源管理', ja: '素材管理' },
  'dependency-test': { zh: '依赖测试', ja: '依存関係の検証' },
}
export function typeLabel(type: string, lang: Locale) {
  if (lang !== 'en') return Object.hasOwn(types, type) ? types[type][lang] : lang === 'ja' ? 'その他' : '其他类型'
  if (type === 'model') return '3D model'
  if (type === 'hdri') return 'HDRI'
  return type.replaceAll('-', ' ').replace(/^./, s => s.toUpperCase()).replace(/\bAi\b/g, 'AI').replace(/\bCli\b/g, 'CLI')
}

export function platformLabel(value: string, lang: Locale) {
  return value === 'Browser' ? say(lang)('Browser', '浏览器', 'ブラウザ') : value
}

// Names of creators, products and their works stay as credited at the source.
const linkNames: Names = {
  License: { zh: '许可协议', ja: 'ライセンス' },
  Source: { zh: '原始来源', ja: '配布元' },
  Download: { zh: '下载', ja: 'ダウンロード' },
  Downloads: { zh: '下载', ja: 'ダウンロード' },
  'Model card': { zh: '模型说明', ja: 'モデルカード' },
  Manual: { zh: '使用手册', ja: 'マニュアル' },
  Documentation: { zh: '文档', ja: 'ドキュメント' },
  'Code & setup': { zh: '源码与安装', ja: 'ソースと導入手順' },
  Upstream: { zh: '上游项目', ja: '開発元' },
  Attribution: { zh: '署名说明', ja: 'クレジット表記' },
  Guidelines: { zh: '使用指南', ja: '利用ガイド' },
  Demo: { zh: '演示', ja: 'デモ' },
  Tutorial: { zh: '教程', ja: 'チュートリアル' },
  'Setup & CLI': { zh: '安装与命令行', ja: '導入とコマンドライン' },
  Metadata: { zh: '元数据', ja: 'メタデータ' },
  Example: { zh: '示例', ja: '使用例' },
  Installation: { zh: '安装', ja: 'インストール' },
  Extensions: { zh: '扩展', ja: '拡張機能' },
  Project: { zh: '项目主页', ja: 'プロジェクト' },
  'Source & demo': { zh: '来源与演示', ja: '配布元とデモ' },
  'Shot assembly': { zh: '镜头组装', ja: 'カットの組み立て' },
  'Build shots': { zh: '镜头制作', ja: 'カット制作' },
  Mesh: { zh: '网格', ja: 'メッシュ' },
  Textures: { zh: '贴图', ja: 'テクスチャ' },
  Lighting: { zh: '灯光', ja: '照明' },
  Day: { zh: '日景', ja: '昼景' },
  Night: { zh: '夜景', ja: '夜景' },
  'Data registry': { zh: '数据目录', ja: 'データ一覧' },
  Terms: { zh: '使用条款', ja: '利用規約' },
  'License tiers': { zh: '许可等级', ja: 'ライセンス区分' },
  'Content Library terms': { zh: '素材库条款', ja: '素材ライブラリの規約' },
  'Asset page': { zh: '素材页面', ja: '素材ページ' },
  'System requirements': { zh: '系统要求', ja: 'システム要件' },
  Limitations: { zh: '使用限制', ja: '制約' },
  'API guide': { zh: 'API 指南', ja: 'APIガイド' },
  'Live API terms': { zh: '实时 API 条款', ja: 'ライブAPIの利用規約' },
  'FFprobe manual': { zh: 'FFprobe 手册', ja: 'FFprobeマニュアル' },
  'FFmpeg manual': { zh: 'FFmpeg 手册', ja: 'FFmpegマニュアル' },
  'Volume Properties': { zh: '体积属性', ja: 'ボリューム設定' },
  Flow: { zh: '流体源', ja: 'フロー' },
  Effector: { zh: '效应器', ja: 'エフェクター' },
  Cache: { zh: '缓存', ja: 'キャッシュ' },
  Particles: { zh: '粒子', ja: 'パーティクル' },
  'Asset licence and website terms': { zh: '素材许可与网站条款', ja: '素材ライセンスとサイトの規約' },
  'Author’s project': { zh: '作者的工程', ja: '作者のプロジェクト' },
  'Quick start': { zh: '快速开始', ja: 'クイックスタート' },
  Assets: { zh: '素材', ja: '素材' },
  'Command order': { zh: '命令顺序', ja: 'コマンドの順序' },
}
export function linkLabel(label: string, lang: Locale) {
  return names(linkNames, label, lang).replace(' · reference only', say(lang)(' · reference only', ' · 仅供参考', ' · 参照のみ'))
}

// Translate the short scope notes while leaving license codes verbatim.
// Unrecognized qualifications remain visible as written by the contributor.
const qualifications: Names = {
  'Public Domain': { zh: '公有领域', ja: 'パブリックドメイン' },
  'Apache-2.0 (tool). Check Blender and asset terms separately.': { zh: '工具为 Apache-2.0。Blender 与素材条款需另行核对。', ja: 'ツールは Apache-2.0。Blender と素材の規約は個別に確認。' },
  'Apache-2.0 (tool). Review FFmpeg separately.': { zh: '工具为 Apache-2.0。FFmpeg 许可需另行核对。', ja: 'ツールは Apache-2.0。FFmpeg のライセンスは個別に確認。' },
  'ActionVFX license': { zh: 'ActionVFX 许可', ja: 'ActionVFX ライセンス' },
  'Check source': { zh: '请查阅原始条款', ja: '配布元の規約を確認' },
  'Check source by edition': { zh: '按版本查阅原始条款', ja: 'エディション別に配布元で確認' },
  'Check source for version': { zh: '版本需查阅原始条款', ja: 'バージョンは配布元で確認' },
  'Apache-2.0 (current source)': { zh: 'Apache-2.0（当前源码）', ja: 'Apache-2.0（現行のソース）' },
  'Apache-2.0 (tool). Check dependencies separately.': { zh: '工具为 Apache-2.0。依赖需另行核对。', ja: 'ツールは Apache-2.0。依存関係は別途確認。' },
  'Apache-2.0 (tool). Check the local FFmpeg build separately.': { zh: '工具为 Apache-2.0。本机 FFmpeg 构建需另行核对。', ja: 'ツールは Apache-2.0。手元の FFmpeg ビルドは別途確認。' },
  'Apache-2.0 (tool). Review OpenEXR and NumPy separately.': { zh: '工具为 Apache-2.0。OpenEXR 和 NumPy 需另行核对。', ja: 'ツールは Apache-2.0。OpenEXR と NumPy は別途確認。' },
  'Apache-2.0 with exceptions': { zh: 'Apache-2.0（含例外条款）', ja: 'Apache-2.0（例外条項あり）' },
  'check codecs and dependencies': { zh: '请核对编解码器与依赖', ja: 'コーデックと依存関係を確認' },
  'check distributed components': { zh: '请核对分发的各组件', ja: '配布される各構成要素を確認' },
  'see source terms': { zh: '参阅来源条款', ja: '配布元の規約を参照' },
  'BSD-3-Clause and file notices': { zh: 'BSD-3-Clause 与各文件声明', ja: 'BSD-3-Clause と各ファイルの注記' },
  'check example data': { zh: '请核对示例数据', ja: 'サンプルデータを確認' },
  'configurations and LUTs may differ': { zh: '配置和 LUT 可能适用不同条款', ja: '設定と LUT は条件が異なる場合あり' },
  'proprietary, edition-specific': { zh: '专有许可，取决于版本', ja: 'プロプライエタリ、エディション別' },
  'WorldCover product': { zh: 'WorldCover 产品', ja: 'WorldCover 製品' },
  'texture page': { zh: '贴图页面', ja: 'テクスチャページ' },
  'CC0 1.0 assets': { zh: '素材为 CC0 1.0', ja: '素材は CC0 1.0' },
  'separate site and live API terms': { zh: '网站和实时 API 条款另计', ja: 'サイトとライブ API は別規約' },
  'CC0 1.0 models': { zh: '模型为 CC0 1.0', ja: 'モデルは CC0 1.0' },
  'downloadable assets covered by site license': { zh: '适用于网站许可覆盖的可下载素材', ja: 'サイトの許諾対象のダウンロード素材' },
  'free model listings': { zh: '所列免费模型', ja: '掲載されている無料モデル' },
  'listed free VDB simulations': { zh: '所列免费 VDB 模拟', ja: '掲載されている無料 VDB シミュレーション' },
  'Copernicus Sentinel terms': { zh: 'Copernicus Sentinel 条款', ja: 'Copernicus Sentinel 規約' },
  'see data notice': { zh: '参阅数据声明', ja: 'データの注記を参照' },
  'included with Blender': { zh: 'Blender 自带', ja: 'Blender に同梱' },
  'GPL-2.0 repository': { zh: '仓库采用 GPL-2.0', ja: 'リポジトリは GPL-2.0' },
  'check individual files': { zh: '请逐个核对文件', ja: '各ファイルを確認' },
  'by component': { zh: '取决于组件', ja: '構成要素による' },
  'check each component': { zh: '请逐个核对组件', ja: '構成要素ごとに確認' },
  'review data and citation notices': { zh: '请核对数据与引用声明', ja: 'データと引用の注意事項を確認' },
  'LGPL / GPL by build': { zh: 'LGPL / GPL，取决于构建', ja: 'ビルドにより LGPL / GPL' },
  'MIT code': { zh: '代码为 MIT', ja: 'コードは MIT' },
  'verify weights and binaries separately': { zh: '权重和二进制文件需另行核对', ja: '重みとバイナリは別途確認' },
  'check chosen weights': { zh: '请核对所选权重', ja: '選んだ重みを確認' },
  'code': { zh: '代码', ja: 'コード' },
  'library': { zh: '程序库', ja: 'ライブラリ' },
  'Manual': { zh: '手册', ja: 'マニュアル' },
  'CC BY-SA 4.0 or later, except where noted': { zh: '除另有说明，适用 CC BY-SA 4.0 或更高版本', ja: '別記がなければ CC BY-SA 4.0 以降' },
  'Multiple source licenses': { zh: '多种来源许可', ja: '複数の配布元ライセンス' },
  'see attribution': { zh: '参阅署名说明', ja: 'クレジットを参照' },
  'check product terms': { zh: '请核对产品条款', ja: '製品の規約を確認' },
  'NASA media guidelines': { zh: 'NASA 媒体指南', ja: 'NASA メディアガイドライン' },
  'check individual credits': { zh: '请逐项核对署名', ja: '各クレジットを確認' },
  'per-image review': { zh: '逐图核对', ja: '画像ごとに確認' },
  'review document and figures': { zh: '请核对文档与插图', ja: '文書と図版を確認' },
  'check individual metadata': { zh: '请逐项核对元数据', ja: '各メタデータを確認' },
  'check metadata and cite subset': { zh: '请核对元数据并注明所用子集', ja: 'メタデータを確認し、使用した範囲を明記' },
  'attribution required': { zh: '必须署名', ja: 'クレジット表記必須' },
  'Per asset': { zh: '取决于素材', ja: '素材ごとに異なる' },
  'CC0 or Royalty Free, check distribution terms': { zh: 'CC0 或 Royalty Free，请核对分发条款', ja: 'CC0 または Royalty Free。配布条件を確認' },
  'Proprietary': { zh: '专有许可', ja: 'プロプライエタリ' },
  'Read upstream terms for text, figures and data': { zh: '请查阅上游关于文字、插图和数据的条款', ja: '文章、図版、データは提供元の規約を確認' },
  'Standard License': { zh: '标准许可', ja: '標準ライセンス' },
}
export function licenseLabel(value: string, lang: Locale) {
  return value.split(' · ').map(note => names(qualifications, note, lang)).join(' · ')
}
